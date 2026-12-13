// SPDX-License-Identifier: GPL-2.0-or-later
use crate::{fail, Result};
use std::net::{IpAddr, Ipv4Addr, Ipv6Addr};

// Native record, never serialized or read from a file.
#[repr(C)]
#[derive(Clone, Debug)]
pub struct Record {
    pub counters: [u64; 10],
    pub kind: u32,
    pub index: u32,
    pub flags: u32,
    pub mtu: u32,
    pub typ: u32,
    pub family: u32,
    pub prefix: u32,
    pub aux: u32,
    pub len: u32,
    pub addr: [u8; 16],
    pub other: [u8; 16],
    pub bytes: [u8; 256],
    pub name: [u8; 16],
}
const _: () = assert!(std::mem::size_of::<Record>() == 424);

impl Record {
    pub fn name(&self) -> &str {
        let n = self
            .name
            .iter()
            .position(|&x| x == 0)
            .unwrap_or(self.name.len());
        std::str::from_utf8(&self.name[..n]).unwrap_or("")
    }
    pub fn ip(&self) -> IpAddr {
        ip(self.family, self.addr)
    }
    pub fn other(&self) -> IpAddr {
        ip(self.family, self.other)
    }
    pub fn mac(&self) -> Option<String> {
        (self.len != 0).then(|| {
            self.bytes[..self.len as usize]
                .iter()
                .map(|x| format!("{x:02x}"))
                .collect::<Vec<_>>()
                .join(":")
        })
    }
    pub fn link_type(&self) -> Option<&'static str> {
        match self.typ {
            6 => Some("ether"),
            23 => Some("ppp"),
            24 => Some("loopback"),
            209 => Some("bridge"),
            _ => None,
        }
    }
    pub fn flags(&self) -> Vec<&'static str> {
        [
            "UP",
            "BROADCAST",
            "DEBUG",
            "LOOPBACK",
            "POINTOPOINT",
            "NOTRAILERS",
            "RUNNING",
            "NOARP",
            "PROMISC",
            "ALLMULTI",
            "OACTIVE",
            "SIMPLEX",
            "LINK0",
            "LINK1",
            "LINK2",
            "MULTICAST",
        ]
        .into_iter()
        .enumerate()
        .filter_map(|(i, f)| (self.flags & (1 << i) != 0).then_some(f))
        .collect()
    }
    pub fn scope(&self) -> &'static str {
        if self.kind == 4 {
            if self.flags & 0x200000 != 0 {
                "host"
            } else if self.flags & 2 == 0 {
                "link"
            } else {
                "global"
            }
        } else {
            match self.ip() {
                a if a.is_loopback() => "host",
                IpAddr::V4(a) if a.is_link_local() => "link",
                IpAddr::V6(a) if a.is_unicast_link_local() => "link",
                _ => "global",
            }
        }
    }
}
fn ip(family: u32, b: [u8; 16]) -> IpAddr {
    if family == 4 {
        IpAddr::V4(Ipv4Addr::new(b[0], b[1], b[2], b[3]))
    } else {
        IpAddr::V6(Ipv6Addr::from(b))
    }
}

#[derive(Default, Debug)]
pub struct State {
    pub links: Vec<Record>,
    pub rows: Vec<Record>,
    pub stats: Vec<Record>,
}
impl State {
    pub fn link(&self, id: u32) -> Option<&Record> {
        self.links.iter().find(|r| r.index == id)
    }
    pub fn named(&self, name: &str) -> Option<&Record> {
        self.links
            .iter()
            .find(|r| r.name() == name)
            .or_else(|| self.link(name.strip_prefix("if")?.parse().ok()?))
    }
    pub fn check(&mut self, stats: bool) -> Result<()> {
        for (i, l) in self.links.iter().enumerate() {
            if l.name().is_empty()
                || l.index == 0
                || self.links[..i]
                    .iter()
                    .any(|r| r.index == l.index || r.name() == l.name())
            {
                return fail("Inconsistent interface list");
            }
            if stats
                && self
                    .stats
                    .iter()
                    .filter(|s| s.index == l.index && s.name() == l.name())
                    .count()
                    != 1
            {
                return fail("Interface changed during statistics read");
            }
        }
        // Associate addresses from the same getifaddrs snapshot by exact name.
        for r in &mut self.rows {
            if r.kind == 2 {
                let Some(l) = self.links.iter().find(|l| l.name() == r.name()) else {
                    return fail("Interface disappeared");
                };
                r.index = l.index;
            } else if r.index != 0 && !self.links.iter().any(|l| l.index == r.index) {
                return fail("Interface disappeared during routing table read");
            }
        }
        Ok(())
    }
}
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Prefix(pub IpAddr, pub u32);
impl Prefix {
    pub fn parse(s: &str) -> Result<Self> {
        let (a, b) = s.split_once('/').map_or((s, None), |(a, b)| (a, Some(b)));
        if let Ok(ip) = a.parse::<IpAddr>() {
            let width = if ip.is_ipv4() { 32 } else { 128 };
            if let Some(len) = b
                .map_or(Some(width), |x| x.parse::<u32>().ok())
                .filter(|n| *n <= width)
            {
                return Ok(Self(ip, len));
            }
        }
        fail(&format!("Invalid prefix: {s}"))
    }
    pub fn contains(self, addr: IpAddr) -> bool {
        match (self.0, addr) {
            (IpAddr::V4(x), IpAddr::V4(y)) => {
                (u32::from(x) ^ u32::from(y)).leading_zeros() >= self.1
            }
            (IpAddr::V6(x), IpAddr::V6(y)) => {
                (u128::from(x) ^ u128::from(y)).leading_zeros() >= self.1
            }
            _ => false,
        }
    }
}
