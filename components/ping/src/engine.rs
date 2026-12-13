// SPDX-License-Identifier: BSD-3-Clause
use crate::{options::Options, Result};
use std::collections::HashMap;
use std::fmt::Write;

pub fn checksum(bytes: &[u8]) -> u16 {
    let mut sum = 0u64;
    for pair in bytes.chunks(2) {
        sum += u16::from_be_bytes([pair[0], *pair.get(1).unwrap_or(&0)]) as u64;
    }
    while sum > 65535 {
        sum = (sum & 65535) + (sum >> 16)
    }
    !(sum as u16)
}
pub fn packet(o: &Options, v6: bool, id: u16, seq: u16, time: u64) -> Result<Vec<u8>> {
    if o.size > if v6 { 65527 } else { 65507 } {
        return Err((2, "invalid packet size".into()));
    }
    let mut v = Vec::new();
    v.try_reserve_exact(o.size + 8)
        .map_err(|_| (2, "memory allocation failed".into()))?;
    v.extend_from_slice(&[if v6 { 128 } else { 8 }, 0, 0, 0]);
    v.extend_from_slice(&id.to_be_bytes());
    v.extend_from_slice(&seq.to_be_bytes());
    for i in 0..o.size {
        v.push(if o.pattern.is_empty() {
            if o.has('p') {
                0
            } else {
                i as u8
            }
        } else {
            o.pattern[i % o.pattern.len()]
        });
    }
    if o.size >= 16 {
        v[8..16].copy_from_slice(&(time / 1_000_000).to_le_bytes());
        v[16..24].copy_from_slice(&(time % 1_000_000).to_le_bytes());
    }
    if !v6 {
        let c = checksum(&v);
        v[2..4].copy_from_slice(&c.to_be_bytes())
    }
    Ok(v)
}
pub enum Message<'a> {
    Echo {
        seq: u16,
        body: &'a [u8],
        ttl: i32,
        corrupt: bool,
        options: &'a [u8],
    },
    Error(u16, String),
}
fn word(p: &[u8]) -> u16 {
    u16::from_be_bytes([p[0], p[1]])
}
// Darwin livre un en-tête IP sur le socket v4, un message ICMP seul en v6.
pub fn decode<'a>(
    mut data: &'a [u8],
    v6: bool,
    id: u16,
    mut ttl: i32,
    target: &[u8; 16],
) -> Option<Message<'a>> {
    let mut options = &data[0..0];
    if !v6 && data.first()? >> 4 == 4 {
        let n = (data[0] & 15) as usize * 4;
        if n < 20 || n > data.len() || data[9] != 1 {
            return None;
        }
        ttl = data[8] as i32;
        options = &data[20..n];
        data = &data[n..];
    }
    if data.len() < 8 {
        return None;
    }
    if data[0] == if v6 { 129 } else { 0 } {
        if data[1] != 0 || word(&data[4..]) != id {
            return None;
        }
        return Some(Message::Echo {
            seq: word(&data[6..]),
            body: data,
            ttl,
            corrupt: !v6 && checksum(data) != 0,
            options,
        });
    }
    let quoted = &data[8..];
    let offset = if v6 {
        if quoted.len() < 48
            || quoted[0] >> 4 != 6
            || quoted[6] != 58
            || quoted[24..40] != target[..]
        {
            return None;
        }
        40
    } else {
        if quoted.len() < 28
            || quoted[0] >> 4 != 4
            || quoted[9] != 1
            || quoted[16..20] != target[..4]
            || checksum(data) != 0
        {
            return None;
        }
        let n = (quoted[0] & 15) as usize * 4;
        if n < 20 || n + 8 > quoted.len() {
            return None;
        }
        n
    };
    let inner = &quoted[offset..];
    if inner[0] != if v6 { 128 } else { 8 } || inner[1] != 0 || word(&inner[4..]) != id {
        return None;
    }
    let desc = match (v6, data[0], data[1]) {
        (false, 3, 0) => "Destination Net Unreachable",
        (false, 3, 1) => "Destination Host Unreachable",
        (false, 3, 3) => "Destination Port Unreachable",
        (false, 3, 4) => "Frag needed and DF set",
        (false, 11, 0) => "Time to live exceeded",
        (true, 1, 0) => "Destination unreachable: No route",
        (true, 1, 3) => "Destination unreachable: Address unreachable",
        (true, 1, 4) => "Destination unreachable: Port unreachable",
        (true, 3, 0) => "Time exceeded: Hop limit",
        (true, 2, _) => "Packet too big",
        (false, 3 | 11 | 12, _) | (true, 1 | 3 | 4, _) => "ICMP error",
        _ => return None,
    };
    Some(Message::Error(word(&inner[6..]), desc.into()))
}

#[derive(Default)]
struct Slot {
    time: u64,
    received: bool,
    error: bool,
}
#[derive(Default)]
pub struct Stats {
    pub sent: u64,
    pub received: u64,
    pub errors: u64,
    pub duplicates: u64,
    pub corrupt: u64,
    pub last: u64,
    pub max: u64,
    min: u64,
    sum: f64,
    squares: f64,
    ewma: u64,
    pipe: u16,
    slots: HashMap<u16, Slot>,
}
pub fn millis(us: u64) -> String {
    format!("{}.{:03}", us / 1000, us % 1000)
}
pub fn stamp(now: u64) -> String {
    format!("[{}.{:06}] ", now / 1_000_000, now % 1_000_000)
}
pub fn precision(t: u64, exact: bool) -> String {
    if exact || t < 1000 {
        return millis(t);
    }
    if t < 9995 {
        return format!("{}.{:02}", (t + 5) / 1000, (t + 5) % 1000 / 10);
    }
    if t < 99950 {
        return format!("{}.{}", (t + 50) / 1000, (t + 50) % 1000 / 100);
    }
    ((t + 500) / 1000).to_string()
}
fn loss(sent: u64, received: u64) -> String {
    let x = ((sent - received) as f64 * 100. / sent as f64) as f32;
    if x == 0. {
        return "0".into();
    }
    let exp = x.log10().floor() as i32;
    if exp < -4 {
        let v = format!("{x:.5e}");
        let (mantissa, exponent) = v.split_once('e').unwrap();
        return format!(
            "{}e{:+03}",
            mantissa.trim_end_matches('0').trim_end_matches('.'),
            exponent.parse::<i32>().unwrap()
        );
    }
    format!("{:.*}", (5 - exp) as usize, x)
        .trim_end_matches('0')
        .trim_end_matches('.')
        .into()
}
// Même ordre des opérations que llsqrt et finish de l'édition figée.
fn deviation(a: u64) -> u64 {
    if a == 0 {
        return 0;
    }
    let mut x = a;
    loop {
        let y = ((x as u128 + (a / x) as u128) / 2) as u64;
        if y >= x {
            return x;
        }
        x = y
    }
}
impl Stats {
    pub fn record(&mut self, now: u64, time: u64) -> Result<()> {
        self.sent = self
            .sent
            .checked_add(1)
            .ok_or((2, "sequence exhausted".into()))?;
        self.last = now;
        if self.slots.len() < 65536 {
            self.slots
                .try_reserve(1)
                .map_err(|_| (2, "memory allocation failed".into()))?
        }
        self.slots.insert(
            self.sent as u16,
            Slot {
                time,
                ..Default::default()
            },
        );
        Ok(())
    }
    pub fn outstanding(&self) -> String {
        if self
            .slots
            .get(&(self.sent as u16))
            .is_some_and(|s| !s.received)
        {
            format!("no answer yet for icmp_seq={}\n", self.sent as u16)
        } else {
            String::new()
        }
    }
    pub fn interval(&self, o: &Options) -> u64 {
        if o.has('A') && self.ewma > 0 {
            ((self.ewma / 8 + 500) / 1000).max(2)
        } else {
            o.interval
        }
    }
    pub fn linger(&self, o: &Options) -> u64 {
        if self.received == 0 {
            o.wait
        } else {
            (2 * self.max).max(1000 * self.interval(o))
        }
    }
    pub fn complete(&self, o: &Options, elapsed: u64) -> bool {
        (o.count != 0 && self.received + self.errors >= o.count)
            || (o.deadline != 0 && (self.errors > 0 || elapsed >= o.deadline))
    }
    pub fn error(&mut self, seq: u16) -> bool {
        let Some(slot) = self.slots.get_mut(&seq) else {
            return false;
        };
        if slot.error || slot.received {
            return false;
        }
        slot.error = true;
        self.errors += 1;
        true
    }
    pub fn timing(&self, seq: u16, body: &[u8], now: u64) -> Option<u64> {
        let slot = self.slots.get(&seq)?;
        if body.len() >= 24
            && (body[8..16] != (slot.time / 1_000_000).to_le_bytes()
                || body[16..24] != (slot.time % 1_000_000).to_le_bytes())
        {
            return None;
        }
        Some(now.saturating_sub(slot.time))
    }
    pub fn reply(
        &mut self,
        o: &Options,
        seq: u16,
        len: usize,
        ttl: i32,
        from: &str,
        us: u64,
        bad: bool,
    ) -> Option<String> {
        let slot = self.slots.get_mut(&seq)?;
        if slot.error {
            return None;
        }
        let dup = slot.received && !bad;
        let timed = o.size >= 16 && len >= 24;
        if !bad {
            let gap = (self.sent as u16).wrapping_sub(seq);
            if gap < 32768 {
                self.pipe = self.pipe.max(gap + 1)
            }
            if timed {
                if self.received + self.duplicates == 0 {
                    self.min = us
                }
                self.min = self.min.min(us);
                self.max = self.max.max(us);
                self.sum += us as f64;
                self.squares += (us as f64) * (us as f64);
                self.ewma = if self.ewma == 0 {
                    us * 8
                } else {
                    self.ewma - self.ewma / 8 + us
                };
            }
            if dup {
                self.duplicates += 1
            } else {
                slot.received = true;
                self.received += 1
            }
        } else {
            self.corrupt += 1
        }
        if o.has('q') {
            return Some(String::new());
        }
        if o.has('f') {
            return Some(if bad { "\x08C" } else { "\x08 \x08" }.into());
        }
        let mut line = format!("{len} bytes from {from}: icmp_seq={seq}");
        if let Some(id) = o.id.filter(|_| o.has('v')) {
            write!(line, " ident={id}").unwrap()
        }
        if ttl >= 0 {
            write!(line, " ttl={ttl}").unwrap()
        }
        if len < o.size + 8 {
            return Some(line + " (truncated)\n");
        }
        if timed {
            write!(line, " time={} ms", precision(us, o.has('3'))).unwrap()
        }
        if dup {
            line.push_str(" (DUP!)")
        }
        if bad {
            line.push_str(" (BAD CHECKSUM!)")
        }
        if o.has('a') {
            line.push('\x07')
        }
        line.push('\n');
        Some(line)
    }
    pub fn snapshot(&self, o: &Options) -> String {
        let lost = (self.sent - self.received) as u128 * 100 / self.sent.max(1) as u128;
        let mut s = format!("\r{}/{} packets, {lost}% loss", self.received, self.sent);
        if self.received > 0 && o.size >= 16 {
            write!(
                s,
                ", min/avg/ewma/max = {}/{}/{}/{} ms",
                millis(self.min),
                millis((self.sum / (self.received + self.duplicates) as f64) as u64),
                millis(self.ewma / 8),
                millis(self.max)
            )
            .unwrap()
        }
        s + "\n"
    }
    pub fn finish(&self, o: &Options, host: &str) -> (String, u8) {
        let mut s = format!(
            "\n--- {host} ping statistics ---\n{} packets transmitted, {} received",
            self.sent, self.received
        );
        for (n, label) in [
            (self.duplicates, "duplicates"),
            (self.corrupt, "corrupted"),
            (self.errors, "errors"),
        ] {
            if n > 0 {
                write!(s, ", +{n} {label}").unwrap()
            }
        }
        if self.sent > 0 {
            write!(
                s,
                ", {}% packet loss, time {}ms",
                loss(self.sent, self.received),
                (self.last + 500) / 1000
            )
            .unwrap()
        }
        s.push('\n');
        let mut fields = Vec::new();
        if self.received > 0 && o.size >= 16 {
            let n = (self.received + self.duplicates) as f64;
            let avg = (self.sum / n) as u64;
            let var = if self.sum < i32::MAX as f64 {
                (self.squares - self.sum * self.sum / n) / n
            } else {
                self.squares / n - (avg as f64).powi(2)
            };
            fields.push(format!(
                "rtt min/avg/max/mdev = {}/{}/{}/{} ms",
                millis(self.min),
                millis(avg),
                millis(self.max),
                millis(deviation(var as u64))
            ));
        }
        if self.pipe > 1 {
            fields.push(format!("pipe {}", self.pipe))
        }
        if self.received > 0 && self.sent > 1 && (o.has('A') || o.has('f') || o.interval == 0) {
            fields.push(format!(
                "ipg/ewma {}/{} ms",
                millis(self.last / (self.sent - 1)),
                millis(self.ewma / 8)
            ))
        }
        s.push_str(&fields.join(", "));
        s.push('\n');
        (
            s,
            u8::from(self.received == 0 || (o.deadline != 0 && self.received < o.count)),
        )
    }
}
