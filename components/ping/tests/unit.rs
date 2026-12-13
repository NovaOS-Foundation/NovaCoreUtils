// SPDX-License-Identifier: BSD-3-Clause
use crate::{engine::*, options::*, Output};

fn args(values: &[&str]) -> Options {
    let words: Vec<_> = values.iter().map(|s| s.to_string()).collect();
    parse(&words, &mut Output::default(), false, false).unwrap()
}
#[test]
fn checksum_and_pattern() {
    let o = args(&["-q", "-pabc", "-s5", "127.0.0.1"]);
    let p = packet(&o, false, 0x1234, 256, 0).unwrap();
    assert_eq!(&p[4..], &[0x12, 0x34, 1, 0, 0xab, 12, 0xab, 12, 0xab]);
    assert_eq!(checksum(&p), 0);
    assert_eq!(
        checksum(&[0x00, 0x01, 0xf2, 0x03, 0xf4, 0xf5, 0xf6, 0xf7]),
        0x220d
    )
}
#[test]
fn sizes() {
    let mut o = Options::new();
    for (six, max) in [(true, 65527), (false, 65507)] {
        o.size = max;
        assert!(o.check_size(six).is_ok());
        assert_eq!(packet(&o, six, 1, 1, 0).unwrap().len(), max + 8);
        o.size += 1;
        assert!(o.check_size(six).is_err());
        assert!(packet(&o, six, 1, 1, 0).is_err());
    }
    o.size = usize::MAX;
    assert!(packet(&o, false, 1, 1, 0).is_err())
}
#[test]
fn reject_wrong_ids_and_short_headers() {
    let mut echo = vec![0u8; 28];
    echo[0] = 0x45;
    echo[8] = 37;
    echo[9] = 1;
    echo[25] = 22;
    echo[27] = 1;
    let c = checksum(&echo[20..]);
    echo[22..24].copy_from_slice(&c.to_be_bytes());
    for i in 0..28 {
        assert!(decode(&echo[..i], false, 22, -1, &[0; 16]).is_none())
    }
    assert!(decode(&echo, false, 21, -1, &[0; 16]).is_none());
    assert!(matches!(
        decode(&echo, false, 22, -1, &[0; 16]),
        Some(Message::Echo {
            seq: 1,
            ttl: 37,
            corrupt: false,
            ..
        })
    ));
    echo[27] = 2;
    assert!(matches!(
        decode(&echo, false, 22, -1, &[0; 16]),
        Some(Message::Echo { corrupt: true, .. })
    ));
    echo[20] = 129;
    assert!(matches!(
        decode(&echo[20..], true, 22, 55, &[0; 16]),
        Some(Message::Echo {
            seq: 2,
            ttl: 55,
            ..
        })
    ));
}
#[test]
fn quoted_icmp_errors() {
    for six in [true, false] {
        let h = if six { 40 } else { 20 };
        let mut buf = vec![0; h + 16];
        buf[0] = if six { 3 } else { 11 };
        buf[8] = if six { 0x60 } else { 0x45 };
        buf[if six { 14 } else { 17 }] = if six { 58 } else { 1 };
        buf[8 + h] = if six { 128 } else { 8 };
        buf[13 + h] = 42;
        buf[15 + h] = 9;
        let c = checksum(&buf);
        buf[2..4].copy_from_slice(&c.to_be_bytes());
        assert!(matches!(
            decode(&buf, six, 42, 0, &[0; 16]),
            Some(Message::Error(9, _))
        ));
        assert!(decode(&buf, six, 42, 0, &[1; 16]).is_none());
        assert!(decode(&buf, six, 43, 0, &[0; 16]).is_none());
        for i in 0..buf.len() {
            assert!(decode(&buf[..i], six, 42, 0, &[0; 16]).is_none())
        }
    }
}
#[test]
fn stale_and_wrapped() {
    let mut stats = Stats::default();
    let p = packet(&Options::new(), false, 42, 1, 88).unwrap();
    assert!(stats.timing(1, &p, 95).is_none());
    stats.record(0, 88).unwrap();
    assert_eq!(stats.timing(1, &p, 95), Some(7));
    for n in 2..=65537 {
        stats.record(n, n).unwrap()
    }
    assert!(stats.timing(1, &p, 100_000).is_none());
    assert_eq!(stats.outstanding(), "no answer yet for icmp_seq=1\n")
}
#[test]
fn expiry_partial_and_late() {
    let o = args(&["-c2", "-i0.5", "-W0.125", "-w1", "::1"]);
    let mut stats = Stats::default();
    stats.record(0, 2).unwrap();
    assert_eq!(stats.linger(&o), 125000);
    stats.record(500000, 500002).unwrap();
    assert!(!stats.complete(&o, 999999));
    stats.reply(&o, 1, 64, 64, "::1", 900000, false).unwrap();
    assert_eq!(stats.linger(&o), 1800000);
    assert!(stats.complete(&o, 1000000));
    assert_eq!(stats.finish(&o, "::1").1, 1);
    assert!(!stats.error(1));
    assert!(stats.error(2));
    assert!(!stats.error(2));
    assert!(stats.reply(&o, 2, 64, 64, "::1", 900000, false).is_none());
    assert_eq!(stats.errors, 1)
}
#[test]
fn thresholds() {
    for (t, s) in [
        (999, "0.999"),
        (1000, "1.00"),
        (1005, "1.01"),
        (9994, "9.99"),
        (9995, "10.0"),
        (99949, "99.9"),
        (99950, "100"),
        (100500, "101"),
    ] {
        assert_eq!(precision(t, false), s);
        assert_eq!(precision(t, true), millis(t));
    }
    assert_eq!(stamp(101000001), "[101.000001] ")
}
#[test]
fn modes_offline() {
    let o = args(&[
        "-AbdrL",
        "-l3",
        "-i0.002",
        "-W0",
        "-e65535",
        "-Q0xff",
        "127.0.0.1",
    ]);
    assert_eq!(
        (o.interval, o.wait, o.preload, o.id, o.tos),
        (2, 0, 3, Some(65535), 255)
    );
    assert!(o.timing().is_ok());
    assert!(args(&["-f", "127.0.0.1"]).timing().is_err());
    assert!(args(&["-i0.001", "::1"]).timing().is_err());
    assert!(args(&["-l2", "-i1073741.824", "::1"]).timing().is_err());
    assert!(args(&["-i2147483.646", "::1"]).timing().is_ok());
    assert!(args(&["-i2147483.647", "::1"]).timing().is_err());
    assert!(args(&["-Hn", "::1"]).has('n'));
    assert!(!args(&["-Hn", "::1"]).has('H'));
    assert!(args(&["-nH", "::1"]).has('H'));
    assert_eq!(args(&["--", "-v"]).hosts, ["-v"]);
}
#[test]
fn option_set() {
    let all = include_str!("../upstream/options")
        .chars()
        .filter(|k| *k != ':')
        .collect::<std::collections::BTreeSet<_>>();
    assert_eq!(all.len(), 40);
    for k in all {
        assert!("h?4bRT6FN3aABcCdDefHiIlLmMnOpqQrsStUvVwW".contains(k))
    }
}
#[test]
fn fractional_conversion_and_no_overflow() {
    let o = args(&[
        "-c9223372036854775807",
        "-w2147483647",
        "-W4294.967295",
        "-i0.0109",
        "::1",
    ]);
    assert_eq!(
        (o.count, o.deadline, o.wait, o.interval),
        (i64::MAX as u64, 2147483647000000, 4294967295, 10)
    );
}
#[test]
fn malformed_frames_cannot_overrun() {
    for v in 0..=255 {
        for n in 0..=80 {
            let mut data = [v; 80];
            data[9] = 1;
            for six in [false, true] {
                let _ = decode(&data[..n], six, 0, 0, &[0; 16]);
            }
        }
    }
}
#[test]
fn controlled_names_and_scope() {
    use crate::darwin::resolve_with;
    let lookup = |host: &str| {
        if host != "localhost" {
            return Err(std::io::Error::other("absent"));
        }
        Ok(["::1", "127.0.0.1"].into_iter().map(|x| x.parse().unwrap()))
    };
    for (family, want) in [(0, "::1"), (6, "::1"), (4, "127.0.0.1")] {
        assert_eq!(
            resolve_with("localhost", family, lookup)
                .unwrap()
                .0
                .to_string(),
            want
        )
    }
    assert_eq!(resolve_with("::1%1", 6, lookup).unwrap().1, 1);
    assert_eq!(
        resolve_with("missing.invalid", 0, lookup).unwrap_err().1,
        "missing.invalid: Name or service not known"
    );
    assert_eq!(
        resolve_with("::1", 4, lookup).unwrap_err().1,
        "::1: Address family for hostname not supported"
    );
}
