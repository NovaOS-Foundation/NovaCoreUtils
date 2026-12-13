// SPDX-License-Identifier: BSD-3-Clause
use crate::{
    engine::{self, stamp, Message, Stats},
    options::{bad, usage, Options},
    Output, Result,
};
use std::{
    ffi::{c_char, CStr, CString},
    io,
    net::{IpAddr, Ipv4Addr, Ipv6Addr, ToSocketAddrs},
    os::fd::{AsRawFd, FromRawFd, OwnedFd},
    time::{Instant, SystemTime, UNIX_EPOCH},
};
extern "C" {
    fn signals_init() -> i32;
    fn interrupted() -> i32;
    fn if_nametoindex(name: *const c_char) -> u32;
    fn echo_socket(six: i32) -> i32;
    fn configure(
        fd: i32,
        six: i32,
        flags: *const c_char,
        iface: u32,
        ttl: i32,
        tos: i32,
        snd: i32,
        df: i32,
        options: *const u8,
        len: u32,
    ) -> i32;
    fn select_source(
        fd: i32,
        six: i32,
        iface: u32,
        dst: *const u8,
        scope: u32,
        src: *mut u8,
        explicit_src: i32,
        sticky: i32,
        connect: i32,
    ) -> i32;
    fn reverse_name(six: i32, ip: *const u8, scope: u32, out: *mut c_char, size: u32) -> i32;
    fn send_echo(
        fd: i32,
        six: i32,
        dst: *const u8,
        scope: u32,
        connected: i32,
        data: *const u8,
        len: usize,
    ) -> isize;
    fn receive_echo(
        fd: i32,
        six: i32,
        data: *mut u8,
        len: usize,
        wait: i32,
        ttl: *mut i32,
        peer: *mut u8,
        stamp: *mut u64,
    ) -> isize;
    fn arc4random_uniform(bound: u32) -> u32;
}
fn failure(action: &str) -> (u8, String) {
    let error = io::Error::last_os_error().to_string();
    (
        2,
        format!("{action}: {}", error.split(" (os error ").next().unwrap()),
    )
}
pub fn signals() -> Result<()> {
    if unsafe { signals_init() } < 0 {
        Err(failure("sigaction"))
    } else {
        Ok(())
    }
}
fn now() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_micros() as u64
}
fn octets(ip: IpAddr) -> [u8; 16] {
    match ip {
        IpAddr::V6(v) => v.octets(),
        IpAddr::V4(v) => {
            let mut b = [0; 16];
            b[..4].copy_from_slice(&v.octets());
            b
        }
    }
}
fn ip(b: [u8; 16], six: bool) -> IpAddr {
    if six {
        Ipv6Addr::from(b).into()
    } else {
        Ipv4Addr::new(b[0], b[1], b[2], b[3]).into()
    }
}
fn index(name: &str) -> Result<u32> {
    if name.is_empty() {
        return Ok(0);
    }
    let s = CString::new(name).unwrap();
    let n = unsafe { if_nametoindex(s.as_ptr()) };
    if n == 0 {
        return bad(format!("unknown iface: {name}"));
    }
    Ok(n)
}
fn resolve(host: &str, family: u8) -> Result<(IpAddr, u32)> {
    resolve_with(host, family, |name| {
        (name, 0)
            .to_socket_addrs()
            .map(|list| list.map(|item| item.ip()))
    })
}
pub(crate) fn resolve_with<I: Iterator<Item = IpAddr>>(
    host: &str,
    family: u8,
    lookup: impl FnOnce(&str) -> io::Result<I>,
) -> Result<(IpAddr, u32)> {
    let (base, zone) = host.split_once('%').unwrap_or((host, ""));
    let invalid = || (2, format!("{host}: Name or service not known"));
    let mut scope = 0;
    let a = if let Ok(a) = base.parse::<IpAddr>() {
        if base != host {
            if a.is_ipv4() || zone.is_empty() {
                return Err(invalid());
            }
            scope = if let Ok(n) = zone.parse() {
                n
            } else {
                index(zone).map_err(|_| invalid())?
            };
        }
        Some(a)
    } else {
        lookup(host)
            .map_err(|_| invalid())?
            .find(|a| family == 0 || (family == 6) == a.is_ipv6())
    };
    match a {
        Some(ip) if family == 0 || (family == 6) == ip.is_ipv6() => Ok((ip, scope)),
        _ => bad(format!("{host}: Address family for hostname not supported")),
    }
}
fn peer_name(addr: IpAddr, scope: u32, lookup: bool) -> String {
    let mut b = [0i8; 1025];
    if lookup
        && unsafe {
            reverse_name(
                addr.is_ipv6() as i32,
                octets(addr).as_ptr(),
                scope,
                b.as_mut_ptr(),
                b.len() as u32,
            )
        } == 0
    {
        let name = unsafe { CStr::from_ptr(b.as_ptr()) }.to_string_lossy();
        if name != addr.to_string() {
            return format!("{name} ({addr})");
        }
    }
    addr.to_string()
}
fn ip_options(o: &Options, six: bool, io: &mut Output) -> Result<Vec<u8>> {
    let hops = o.hosts.len() - 1;
    if hops > 0
        && (six || o.has('R') || hops > 9 || (o.has('T') && (hops > 4 || o.ts != "tsprespec")))
    {
        return usage(io);
    }
    if six && (o.has('R') || o.has('T') || o.has('b')) {
        return bad("IPv4 option on IPv6 socket");
    }
    if !six && o.has('F') {
        return bad("-F requires IPv6");
    }
    if o.has('N') {
        return bad("-N: ICMPv6 Node Information requires a raw socket");
    }
    if o.has('m') {
        return bad("SO_MARK: Protocol not available");
    }
    if o.has('F') {
        return bad("IPV6_FLOWLABEL_MGR: Protocol not available");
    }
    if hops > 0 && o.ts.is_empty() {
        return bad("IPv4 source routing: Operation not supported");
    }
    let mut data = vec![0; 40];
    if o.has('R') {
        data[..4].copy_from_slice(&[1, 7, 39, 4]);
    } else if o.has('T') {
        let (size, format) = match o.ts.as_str() {
            "tsonly" => (40, 0),
            "tsandaddr" => (36, 1),
            _ => (4 + 8 * hops, 3),
        };
        data.truncate(size);
        data[..4].copy_from_slice(&[68, size as u8, 5, format]);
        for (i, h) in o.hosts[..hops].iter().enumerate() {
            data[4 + 8 * i..8 + 8 * i].copy_from_slice(&octets(resolve(h, 4)?.0)[..4])
        }
    } else {
        data.clear()
    }
    Ok(data)
}
fn route_text(mut bytes: &[u8]) -> String {
    let mut text = String::new();
    while let Some(&k) = bytes.first() {
        if k == 0 {
            break;
        }
        if k == 1 {
            text.push_str("\nNOP");
            bytes = &bytes[1..];
            continue;
        }
        let n = bytes.get(1).copied().unwrap_or(0) as usize;
        if n < 3 || n > bytes.len() {
            break;
        }
        let end = (bytes[2] as usize).saturating_sub(1).min(n);
        if k == 7 && end > 3 {
            text.push_str("\nRR: ");
            for a in bytes[3..end].chunks_exact(4) {
                text.push_str(&format!("\t{}\n", Ipv4Addr::new(a[0], a[1], a[2], a[3])))
            }
        } else if k == 68 && end > 4 {
            text.push_str("\nTS: ");
            let chunk = if bytes[3] & 15 == 0 { 4 } else { 8 };
            for a in bytes[4..end].chunks_exact(chunk) {
                if chunk == 8 {
                    text.push_str(&format!("{} ", Ipv4Addr::new(a[0], a[1], a[2], a[3])))
                }
                text.push_str(&format!(
                    "{}\n",
                    u32::from_be_bytes(a[chunk - 4..].try_into().unwrap())
                ))
            }
        }
        bytes = &bytes[n..]
    }
    text
}
struct Socket {
    fd: OwnedFd,
    six: i32,
    addr: [u8; 16],
    scope: u32,
}
fn open(six: bool) -> Result<OwnedFd> {
    let fd = unsafe { echo_socket(six as i32) };
    if fd < 0 {
        return Err(failure("socket"));
    }
    Ok(unsafe { OwnedFd::from_raw_fd(fd) })
}
pub fn run(o: &Options, io: &mut Output) -> Result<u8> {
    let host = o.hosts.last().unwrap();
    if o.id == Some(0) {
        if o.has('v') {
            io.warn("WARNING: ident 0 => forcing raw socket")
        }
        return bad("identifier 0 requires a raw socket");
    }
    let family = o.family();
    let four = if family == 6 { None } else { Some(open(false)) };
    let six = if family == 4 { None } else { Some(open(true)) };
    let (dest, scope) = resolve(host, family)?;
    let v6 = dest.is_ipv6();
    o.check_size(v6)?;
    if o.has('v') {
        let fd = |x: &Option<Result<OwnedFd>>| {
            x.as_ref()
                .and_then(|r| r.as_ref().ok())
                .map(|f| format!("{} (socktype: SOCK_DGRAM)", f.as_raw_fd()))
                .unwrap_or_else(|| "-1 (socktype: 0)".into())
        };
        let af = match family {
            4 => "AF_INET",
            6 => "AF_INET6",
            _ => "AF_UNSPEC",
        };
        io.warn(&format!(
            "sock4.fd: {}, sock6.fd: {}, hints.ai_family: {af}",
            fd(&four),
            fd(&six)
        ));
        io.warn(&format!(
            "ai->ai_family: {}, ai->ai_canonname: '{host}'",
            if v6 { "AF_INET6" } else { "AF_INET" }
        ));
    }
    let options = ip_options(o, v6, io)?;
    let df = match o.mtu.as_str() {
        "" => -1,
        "do" => 1,
        "dont" => 0,
        _ => return bad(format!("-M {}: Operation not supported", o.mtu)),
    };
    let iface = index(&o.device)?;
    if scope != 0 && iface != 0 && scope != iface {
        return bad("scope discrepancy among the nodes");
    }
    if o.source.is_some_and(|s| s.is_ipv6() != v6) {
        return bad("source address family does not match destination");
    }
    if (dest.is_multicast() || dest == Ipv4Addr::BROADCAST) && o.interval < 1000 {
        return bad(
            "minimal interval for multicast ping for user must be >= 1000 ms, use -i 1 (or higher)",
        );
    }
    let socket = Socket {
        fd: if v6 { six } else { four }.unwrap()?,
        six: v6 as i32,
        addr: octets(dest),
        scope,
    };
    let fd = socket.fd.as_raw_fd();
    let flags = CString::new(o.flags.iter().collect::<String>()).unwrap();
    let mut source = o.source.map(octets).unwrap_or_default();
    // Les deux adresses contiennent 16 octets, même pour IPv4. Aucune référence conservée en C.
    unsafe {
        let config = configure(
            fd,
            socket.six,
            flags.as_ptr(),
            iface,
            o.ttl,
            o.tos,
            o.snd,
            df,
            options.as_ptr(),
            options.len() as u32,
        );
        if config < 0 {
            return Err(failure(match (config, v6) {
                (-2, true) => "setsockopt(IPV6_DONTFRAG)",
                (-2, false) => "setsockopt(IP_DONTFRAG)",
                _ => "setsockopt",
            }));
        }
        if select_source(
            fd,
            socket.six,
            iface,
            socket.addr.as_ptr(),
            scope,
            source.as_mut_ptr(),
            o.source.is_some() as i32,
            o.has('B') as i32,
            o.has('C') as i32,
        ) < 0
        {
            return Err(failure("bind/connect"));
        }
    }
    let mut header = format!("PING {host} ({dest}) ");
    if o.source.is_some() || o.has('B') || iface != 0 {
        header.push_str(&format!("from {} {}: ", ip(source, v6), o.device))
    }
    header += &if v6 {
        format!("{} data bytes\n", o.size)
    } else {
        format!(
            "{}({}) bytes of data.\n",
            o.size,
            o.size + 28 + if options.is_empty() { 0 } else { 40 }
        )
    };
    io.out(&header);
    o.timing()?;
    let lookup =
        o.has('H') || (!o.has('n') && host.split('%').next().unwrap().parse::<IpAddr>().is_err());
    let name = peer_name(dest, scope, lookup);
    let status = socket.exchange(o, io, &name, host)?;
    Ok(status)
}
impl Socket {
    fn exchange(&self, o: &Options, io: &mut Output, name: &str, host: &str) -> Result<u8> {
        let id =
            o.id.unwrap_or_else(|| unsafe { arc4random_uniform(65535) as u16 + 1 });
        let mut stats = Stats::default();
        let mut buffer = vec![0; 65535];
        let fd = self.fd.as_raw_fd();
        let start = Instant::now();
        let elapsed = || start.elapsed().as_micros() as u64;
        let mut next = 0;
        let mut stop = if o.deadline == 0 {
            u64::MAX
        } else {
            o.deadline
        };
        while !io.failed {
            match unsafe { interrupted() } {
                1 => break,
                2 => io.err(&stats.snapshot(o)),
                _ => (),
            }
            let at = elapsed();
            if at >= stop || stats.complete(o, at) {
                break;
            }
            if at >= next {
                if o.has('O') {
                    let text = stats.outstanding();
                    if !text.is_empty() {
                        if o.has('D') {
                            io.out(&stamp(now()))
                        }
                        io.out(&text)
                    }
                }
                let time = now();
                let pkt = engine::packet(
                    o,
                    self.six != 0,
                    id,
                    (stats.sent as u16).wrapping_add(1),
                    time,
                )?;
                let wrote = unsafe {
                    send_echo(
                        fd,
                        self.six,
                        self.addr.as_ptr(),
                        self.scope,
                        o.has('C') as i32,
                        pkt.as_ptr(),
                        pkt.len(),
                    )
                };
                if wrote != pkt.len() as isize {
                    return Err(failure("sendmsg"));
                }
                stats.record(at, time)?;
                if o.has('f') && !o.has('q') {
                    io.out(".")
                }
                if o.count != 0 && stats.sent >= o.count && o.deadline == 0 {
                    next = u64::MAX;
                    let wait = stats.linger(o);
                    if wait > 0 {
                        stop = at.saturating_add(wait)
                    }
                } else if stats.sent < o.preload {
                    continue;
                } else {
                    next = at.saturating_add(stats.interval(o) * 1000)
                }
            }
            let wait = next
                .min(stop)
                .saturating_sub(elapsed())
                .div_ceil(1000)
                .min(100) as i32;
            let (mut ttl, mut peer, mut timestamp) = (-1, [0u8; 16], 0u64);
            let n = unsafe {
                receive_echo(
                    fd,
                    self.six,
                    buffer.as_mut_ptr(),
                    buffer.len(),
                    wait,
                    &mut ttl,
                    peer.as_mut_ptr(),
                    &mut timestamp,
                )
            };
            let read = now();
            if n < 0 {
                return Err(failure("recvmsg"));
            }
            if n == 0 || elapsed() >= stop {
                continue;
            }
            let Some(message) =
                engine::decode(&buffer[..n as usize], self.six != 0, id, ttl, &self.addr)
            else {
                continue;
            };
            match message {
                Message::Error(seq, text) => {
                    if stats.error(seq) && !o.has('q') {
                        if o.has('D') {
                            io.out(&stamp(read))
                        }
                        io.out(&format!(
                            "From {} icmp_seq={seq} {text}\n",
                            ip(peer, self.six != 0)
                        ))
                    }
                }
                Message::Echo {
                    seq,
                    body,
                    ttl,
                    corrupt,
                    options,
                } => {
                    if peer != self.addr && !ip(self.addr, self.six != 0).is_multicast() {
                        continue;
                    }
                    let recv = if timestamp == 0 || o.has('U') {
                        read
                    } else {
                        timestamp
                    };
                    let Some(us) = stats.timing(seq, body, recv) else {
                        continue;
                    };
                    let mut line = match stats.reply(
                        o,
                        seq,
                        body.len(),
                        ttl,
                        name,
                        us.min(2_147_999_999),
                        corrupt,
                    ) {
                        Some(s) => s,
                        None => continue,
                    };
                    if !line.is_empty() && !o.has('f') {
                        if o.has('D') {
                            io.out(&stamp(read))
                        }
                        if body.len() >= o.size + 8 && o.size > 16 {
                            let expected = engine::packet(o, self.six != 0, id, seq, 0)?;
                            if let Some(i) = (24..expected.len()).find(|&i| expected[i] != body[i])
                            {
                                line.pop();
                                line.push_str(&format!(
                                    "\nwrong data byte #{} should be 0x{:x} but was 0x{:x}",
                                    i - 8,
                                    expected[i],
                                    body[i]
                                ));
                                for (i, b) in body[24..expected.len()].iter().enumerate() {
                                    if i % 32 == 0 {
                                        line.push_str(&format!("\n#{}\t", i + 16))
                                    }
                                    line.push_str(&format!("{b:x} "))
                                }
                                line.push('\n')
                            }
                        }
                        if !options.is_empty() {
                            line.pop();
                            line += &route_text(options);
                            line.push('\n')
                        }
                    }
                    io.out(&line);
                    if o.has('A') && next != u64::MAX {
                        next = stats.last.saturating_add(stats.interval(o) * 1000)
                    }
                }
            }
        }
        let (text, code) = stats.finish(o, host);
        io.out(&text);
        Ok(code)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn offline_ip_options() {
        let mut io = Output::default();
        for (flag, header, size) in [
            ("-R", [1, 7, 39, 4], 40),
            ("-Ttsonly", [68, 40, 5, 0], 40),
            ("-Ttsandaddr", [68, 36, 5, 1], 36),
            ("-Ttsprespec", [68, 4, 5, 3], 4),
        ] {
            let o =
                crate::options::parse(&[flag.into(), "127.0.0.1".into()], &mut io, false, false)
                    .unwrap();
            let opts = ip_options(&o, false, &mut io).unwrap();
            assert_eq!(opts.len(), size);
            assert_eq!(&opts[..4], &header);
            assert!(ip_options(&o, true, &mut io).is_err())
        }
        let o = crate::options::parse(
            &["-Ttsprespec".into(), "127.0.0.1".into(), "127.0.0.1".into()],
            &mut io,
            false,
            false,
        )
        .unwrap();
        assert_eq!(
            &ip_options(&o, false, &mut io).unwrap()[..8],
            &[68, 12, 5, 3, 127, 0, 0, 1]
        );
        for n in 0..=255 {
            let _ = route_text(&[7, n, n, 0, 1, 2, 3, 4]);
            let _ = route_text(&[68, n, n, 1, 0, 0, 0, 0]);
        }
    }
}
