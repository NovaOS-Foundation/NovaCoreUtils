// SPDX-License-Identifier: GPL-2.0-or-later
use super::*;
use model::{Prefix, Record, State};
use select::Query;
use std::net::IpAddr;

fn record(kind: u32, index: u32, name: &str, ip: &str) -> Record {
    let mut r: Record = unsafe { std::mem::zeroed() };
    r.index = index;
    r.kind = kind;
    r.flags = 1;
    r.name[..name.len()].copy_from_slice(name.as_bytes());
    if !ip.is_empty() {
        match ip.parse().unwrap() {
            IpAddr::V4(a) => {
                r.family = 4;
                r.addr[..4].copy_from_slice(&a.octets());
                r.prefix = 32
            }
            IpAddr::V6(a) => {
                r.family = 6;
                r.addr = a.octets();
                r.prefix = 128
            }
        }
    }
    r
}
fn fixture() -> State {
    let mut s = State::default();
    for (id, name) in [(7, "mock0"), (70000, "mock1"), (33, "q\"\\\t")] {
        let mut l = record(1, id, name, "");
        l.typ = 6;
        l.mtu = 1500;
        l.aux = 1;
        s.links.push(l);
        let mut c = record(3, id, name, "");
        c.counters[0] = u64::MAX;
        s.stats.push(c);
    }
    s.rows.push(record(2, 7, "mock0", "192.0.2.1"));
    s.rows.push(record(2, 7, "mock0", "2001:db8::1"));
    s.rows.push(record(2, 7, "mock0", "192.0.2.9"));
    let mut peer = record(2, 70000, "mock1", "198.51.100.1");
    peer.aux = 1;
    peer.other[..4].copy_from_slice(&[198, 51, 100, 2]);
    s.rows.push(peer);
    for (n, id) in [(1, 7), (2, 70000), (3, 7)] {
        let mut a = record(5, id, "", &format!("192.0.2.{n}0"));
        if n != 2 {
            a.len = 6;
            a.bytes[..6].copy_from_slice(&[2, 0, 0, 0, 0, n])
        }
        s.rows.push(a);
    }
    s.check(true).unwrap();
    s
}
fn draw(s: &State, line: &str) -> Result<String> {
    let args = split(line)?;
    let mut argv = args.as_slice();
    let o = cli::options(&mut argv)?;
    let name = argv[0];
    argv = &argv[1..];
    let (obj, v) = cli::command(name, &mut argv)?;
    cli::admit(obj, v)?;
    render::render(&Query::parse(obj, v, argv, &o)?, s, &o)
}
#[test]
fn dispatch() {
    for (name, _, cmds) in cli::OBJECTS {
        for i in 1..=name.len() {
            let p = &name[..i];
            println!("OBJECT {p} {}", cli::object(p).unwrap().0);
        }
        for (word, _) in *cmds {
            for i in 1..=word.len() {
                let p = &word[..i];
                let v = cli::command(name, &mut &[p][..])
                    .map(|x| x.1)
                    .unwrap_or("?");
                println!("VERB {name} {p} {v}")
            }
        }
    }
    assert!(cli::object("LINK").is_none());
    assert!(cli::object("").is_none());
    assert!(draw(&fixture(), "link s").is_err());
    assert!(draw(&fixture(), "link sh").is_ok());
    assert!(draw(&fixture(), "stats sh").is_err());
}
#[test]
fn snapshots() {
    let mut s = fixture();
    for (i, p) in ["/0", "/27", "/28", "/32"].iter().enumerate() {
        for flag in ["", "-p "] {
            let value = draw(&s, &format!("-j {flag}neigh show to 192.0.2.20{p}")).unwrap();
            println!(
                "DATA {i} {} {}",
                flag.len(),
                value
                    .as_bytes()
                    .iter()
                    .map(|b| format!("{b:02x}"))
                    .collect::<String>()
            );
        }
    }
    assert_eq!(
        draw(&s, "-p -j neigh show to 203.0.113.1").unwrap(),
        "[ ]\n"
    );
    assert!(draw(&s, "-j -s link")
        .unwrap()
        .contains("18446744073709551615"));
    assert!(draw(&s, "-j link").unwrap().contains("q\\\"\\\\\\t"));
    assert!(draw(&s, "a show dev if70000")
        .unwrap()
        .contains("peer 198.51.100.2"));
    assert_eq!(
        draw(&s, "-4 -o a show dev mock0").unwrap().lines().count(),
        2
    );
    assert_eq!(draw(&s, "-j a show to 203.0.113.1").unwrap(), "[]\n");
    assert!(draw(&s, "neigh get 192.0.2.99 dev mock0").is_err());
    s.rows.retain(|a| a.kind != 5);
    assert_eq!(draw(&s, "-j neigh").unwrap(), "[]\n");
    s.links[0].name[0] = b'z';
    assert!(s.check(true).is_err());
    s.links.remove(0);
    assert!(s.check(false).is_err());
}
#[test]
fn route_local_llinfo() {
    let mut s = fixture();
    s.links[0].flags |= 8;
    let mut r = record(4, 7, "", "::1");
    r.flags = 0x405;
    s.rows.push(r.clone());
    s.rows.push(r.clone());
    r.prefix = 0;
    r.addr = [0; 16];
    s.rows.push(r);
    let mut n = record(5, 7, "", "::1");
    n.flags = 0x405;
    s.rows.push(n);
    assert_eq!(draw(&s, "route get ::1").unwrap().lines().count(), 2);
    assert_eq!(draw(&s, "-j -6 neigh").unwrap(), "[]\n");
    assert!(draw(&s, "route get 192.0.2.5").is_err());
    assert!(draw(&s, "-4 route get ::1").is_err());
    assert_eq!(
        draw(&s, "-6 route show default").unwrap().lines().count(),
        1
    );
    assert_eq!(
        draw(&s, "-6 route show match ::1").unwrap().lines().count(),
        3
    );
}
#[test]
fn boundaries() {
    for p in [
        "::/129",
        "2001:db8::/-1",
        "192.0.2.0/33",
        "::/4294967296",
        "::/",
        "host",
    ] {
        assert!(Prefix::parse(p).is_err())
    }
    for p in ["::/0", "::1/128", "192.0.2.0/0", "192.0.2.2/32"] {
        assert!(Prefix::parse(p).is_ok())
    }
    assert!(split(&"x ".repeat(512)).is_err());
    assert!(split("x '").is_err());
    assert!(split("a \0").is_err());
    let mut empty = State::default();
    assert!(empty.check(true).is_ok());
    assert!(draw(&empty, "link show dev if1").is_err());
    assert!(batch(
        "-",
        io::Cursor::new(vec![b'x'; 1_048_577]),
        &Options::default()
    )
    .is_err());
    let mut v = Vec::<Record>::new();
    assert!(v.try_reserve(usize::MAX).is_err());
}
