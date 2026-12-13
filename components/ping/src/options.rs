// SPDX-License-Identifier: BSD-3-Clause
// Les règles et les messages suivent ping.c, ping_common.c et node_info.c.
use crate::{Output, Result};
use std::{
    collections::BTreeSet,
    ffi::{c_char, CString},
    net::IpAddr,
};

const SPEC: &str = include_str!("../upstream/options");
const HELP: &str = include_str!("../upstream/usage");
const NODE: &str = include_str!("../upstream/node");
const QUERIES: &str = include_str!("../upstream/queries");
pub const CONFIG:&str="ping from iputils 20250605\nlibcap: no, IDN: no, NLS: no, error.h: no, getrandom(): no, __fpending(): no\n";

#[derive(Default, Debug)]
pub struct Options {
    pub flags: BTreeSet<char>,
    pub hosts: Vec<String>,
    pub source: Option<IpAddr>,
    pub device: String,
    pub count: u64,
    pub interval: u64,
    pub deadline: u64,
    pub wait: u64,
    pub preload: u64,
    pub size: usize,
    pub pattern: Vec<u8>,
    pub id: Option<u16>,
    pub ttl: i32,
    pub tos: i32,
    pub snd: i32,
    pub mtu: String,
    pub ts: String,
}
impl Options {
    pub fn has(&self, k: char) -> bool {
        self.flags.contains(&k)
    }
    pub fn new() -> Self {
        Self {
            interval: 1000,
            wait: 10_000_000,
            preload: 1,
            size: 56,
            ttl: -1,
            ..Default::default()
        }
    }
    pub fn family(&self) -> u8 {
        if self.has('4') {
            4
        } else if self.has('6') {
            6
        } else {
            0
        }
    }
    pub fn check_size(&self, v6: bool) -> Result<()> {
        let max = if v6 {
            65527
        } else if self.has('T') || self.has('R') || self.hosts.len() > 1 {
            65467
        } else {
            65507
        };
        if self.size > max {
            return Err((
                1,
                format!(
                    "invalid -s value: '{}': out of range: 0 <= value <= {max}",
                    self.size
                ),
            ));
        }
        Ok(())
    }
    pub fn timing(&self) -> Result<()> {
        if self.interval < 2 {
            return bad(
                "cannot flood, minimal interval for user must be >= 2 ms, use -i 0.002 (or higher)",
            );
        }
        if self.interval >= i32::MAX as u64 / self.preload {
            return bad(format!(
                "illegal preload and/or interval: {}",
                self.interval
            ));
        }
        Ok(())
    }
}
pub fn bad<T>(s: impl Into<String>) -> Result<T> {
    Err((2, s.into()))
}
pub fn usage<T>(io: &mut Output) -> Result<T> {
    io.err(HELP);
    bad("")
}
fn integer(s: &str, lo: u64, hi: u64, unsigned: bool) -> Result<u64> {
    let fail = |tail: &str| (1, format!("invalid argument: '{s}'{tail}"));
    let t = s.trim_start_matches(|c: char| c.is_ascii_whitespace());
    let digits = t.strip_prefix(['+', '-']).unwrap_or(t);
    if digits.is_empty() || !digits.bytes().all(|c| c.is_ascii_digit()) {
        return Err(fail(""));
    }
    let overflow = |_| fail(": Numerical result out of range");
    let n = if unsigned {
        let x = digits.parse::<u64>().map_err(overflow)?;
        if t.starts_with('-') {
            x.wrapping_neg()
        } else {
            x
        }
    } else {
        t.parse::<i64>().map_err(overflow)? as u64
    };
    if !(lo..=hi).contains(&n) {
        return Err(fail(&format!(": out of range: {lo} <= value <= {hi}")));
    }
    Ok(n)
}
extern "C" {
    fn parse_decimal(p: *const c_char, tail: *mut usize, range: *mut i32) -> f64;
    fn parse_bits(p: *const c_char, valid: *mut i32) -> i32;
}
fn seconds(s: &str, scale: u64, max: u64, msg: &str, io: &mut Output) -> Result<u64> {
    if s.is_empty() {
        return bad(format!("{msg}: "));
    }
    let (mut end, mut range) = (0, 0);
    let text = CString::new(s).unwrap();
    // L'argument est une chaîne argv sans NUL interne, conservée jusqu'au retour.
    let x = unsafe { parse_decimal(text.as_ptr(), &mut end, &mut range) };
    if range != 0 || end == 0 || end < s.len() {
        io.warn(&format!("option argument contains garbage: {}", &s[end..]));
        io.warn("this will become fatal error in the future");
    }
    if !x.is_finite() || x.is_subnormal() {
        return bad(format!("{msg}: {s}: Numerical result out of range"));
    }
    if x < 0. || x > max as f64 / scale as f64 {
        return bad(format!("{msg}: {s}"));
    }
    Ok((x * scale as f64) as u64)
}
fn bits(s: &str, flow: bool) -> Result<i32> {
    let mut valid = 0;
    let text = CString::new(s).unwrap();
    let x = unsafe { parse_bits(text.as_ptr(), &mut valid) };
    if valid == 0 {
        return bad(format!(
            "{}: {s}",
            if flow {
                "bad value for flowinfo"
            } else {
                "bad TOS value"
            }
        ));
    }
    if flow && !(0..=0xfffff).contains(&x) {
        return bad(format!("flow value is greater than 20 bits: {s}"));
    }
    if !flow && x > 255 {
        return bad(format!(
            "the decimal value of TOS bits must be in range 0-255: {x}"
        ));
    }
    Ok(x)
}
pub fn parse(args: &[String], io: &mut Output, ptr: bool, posix: bool) -> Result<Options> {
    let mut opt = Options::new();
    if let Some(k @ ('4' | '6')) = io.name.chars().last() {
        opt.flags.insert(k);
    }
    if ptr {
        opt.flags.insert('n');
    }
    let mut query = "";
    let mut subject = "";
    let mut words = args.iter();
    while let Some(word) = words.next() {
        if word == "--" {
            opt.hosts.extend(words.cloned());
            break;
        }
        if word == "-" || !word.starts_with('-') {
            opt.hosts.push(word.clone());
            if posix {
                opt.hosts.extend(words.cloned());
                break;
            }
            continue;
        }
        let mut group = word[1..].chars();
        while let Some(k) = group.next() {
            let Some((_, tail)) = SPEC.split_once(k).filter(|_| k != ':') else {
                io.warn(&format!("invalid option -- '{k}'"));
                return usage(io);
            };
            let s = if tail.starts_with(':') {
                let rest = group.as_str();
                group = "".chars();
                if !rest.is_empty() {
                    rest
                } else if let Some(v) = words.next() {
                    v
                } else {
                    io.warn(&format!("option requires an argument -- '{k}'"));
                    return usage(io);
                }
            } else {
                ""
            };
            match k {
                'h' | '?' => return usage(io),
                'V' => {
                    io.out(CONFIG);
                    return Err((0, String::new()));
                }
                '4' if opt.has('6') => return bad("only one -4 or -6 option may be specified"),
                '6' if opt.has('4') => return bad("only one -4 or -6 option may be specified"),
                'R' if opt.has('T') => return bad("only one of -T or -R may be used"),
                'T' => {
                    if opt.has('R') {
                        return bad("only one of -T or -R may be used");
                    }
                    if !matches!(s, "tsonly" | "tsandaddr" | "tsprespec") {
                        return bad(format!("invalid timestamp type: {s}"));
                    }
                    opt.ts = s.into()
                }
                'c' => opt.count = integer(s, 1, i64::MAX as u64, false)?,
                'e' => opt.id = Some(integer(s, 0, 65535, true)? as u16),
                'F' => {
                    bits(s, true)?;
                }
                'i' => opt.interval = seconds(s, 1000, i32::MAX as u64, "bad timing interval", io)?,
                'I' => {
                    let (ip, scope) = s.split_once('%').unwrap_or((s, ""));
                    if s.contains(':') {
                        let a = ip
                            .parse::<std::net::Ipv6Addr>()
                            .map_err(|_| (2, format!("invalid source address: {s}")))?;
                        opt.source = Some(a.into());
                        if s.contains('%') {
                            opt.device = scope.into()
                        }
                    } else if let Ok(a) = s.parse() {
                        opt.source = Some(a)
                    } else {
                        opt.device = s.into()
                    }
                }
                'l' => {
                    opt.preload = integer(s, 1, 65536, false)?;
                    if opt.preload > 3 {
                        return bad(format!(
                            "cannot set preload to value greater than 3: {}",
                            opt.preload
                        ));
                    }
                }
                'm' => {
                    integer(s, 0, u32::MAX as u64, true)?;
                }
                'M' => {
                    if !matches!(s, "do" | "dont" | "want" | "probe") {
                        return bad(format!("invalid -M argument: {s}"));
                    }
                    opt.mtu = s.into();
                }
                'n' => {
                    opt.flags.remove(&'H');
                }
                'N' => {
                    if s == "help" {
                        io.out(NODE);
                        return Err((0, String::new()));
                    }
                    let Some(kind) = QUERIES.lines().find(|q| {
                        if q.ends_with('=') {
                            s.starts_with(q)
                        } else {
                            s == *q
                        }
                    }) else {
                        io.err(NODE);
                        return bad("");
                    };
                    let (field, value, conflict) = if kind.ends_with('=') {
                        (
                            &mut subject,
                            if kind.contains("ipv") { kind } else { "name" },
                            "Subject type conflict\n",
                        )
                    } else {
                        (
                            &mut query,
                            if kind.starts_with("ipv") {
                                &kind[..4]
                            } else {
                                "name"
                            },
                            "Qtype conflict\n",
                        )
                    };
                    if !field.is_empty() && *field != value {
                        io.out(conflict);
                        io.err(NODE);
                        return bad("");
                    }
                    *field = value;
                }
                'p' => {
                    if let Some(i) = s.find(|c: char| !c.is_ascii_hexdigit()) {
                        return bad(format!(
                            "patterns must be specified as hex digits: {}",
                            &s[i..]
                        ));
                    }
                    opt.pattern = s
                        .as_bytes()
                        .chunks(2)
                        .take(16)
                        .map(|p| u8::from_str_radix(std::str::from_utf8(p).unwrap(), 16).unwrap())
                        .collect();
                    if !opt.has('q') {
                        io.out(&format!(
                            "PATTERN: 0x{}\n",
                            opt.pattern
                                .iter()
                                .map(|b| format!("{b:02x}"))
                                .collect::<String>()
                        ))
                    }
                }
                'Q' => opt.tos = bits(s, false)?,
                's' => opt.size = integer(s, 0, i32::MAX as u64, false)? as usize,
                'S' => opt.snd = integer(s, 1, i32::MAX as u64, false)? as i32,
                't' => opt.ttl = integer(s, 0, 255, false)? as i32,
                'w' => opt.deadline = integer(s, 0, i32::MAX as u64, false)? * 1_000_000,
                'W' => opt.wait = seconds(s, 1_000_000, u32::MAX as u64, "bad linger time", io)?,
                'f' => {
                    opt.flags.insert('n');
                }
                _ => (),
            }
            opt.flags.insert(k);
        }
    }
    if ptr && !opt.has('q') {
        io.warn("WARNING: reverse DNS resolution (PTR lookup) disabled, enforce with -H")
    }
    if opt.hosts.is_empty() {
        return bad("usage error: Destination address required");
    }
    if opt.has('f') && !opt.has('i') {
        opt.interval = 0
    }
    Ok(opt)
}
