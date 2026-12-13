// SPDX-License-Identifier: GPL-2.0-or-later
use crate::{
    cli::Options,
    fail,
    model::{Prefix, Record, State},
    syntax, Result,
};
use std::net::IpAddr;

#[derive(Default, Debug)]
pub struct Query<'a> {
    pub obj: &'a str,
    pub dev: Option<&'a str>,
    pub family: u32,
    pub stats: bool,
    pub target: Option<IpAddr>,
    up: Option<bool>,
    scope: Option<&'a str>,
    prefix: Option<Prefix>,
    mode: &'a str,
    via: Option<Prefix>,
    typ: Option<&'a str>,
    local: bool,
    proxy: bool,
    default_only: bool,
}
fn take<'a>(words: &mut std::slice::Iter<'_, &'a str>) -> Result<&'a str> {
    words.next().copied().ok_or((
        255,
        "Command line is not complete. Try option \"help\"\n".into(),
    ))
}
impl<'a> Query<'a> {
    pub fn parse(obj: &'a str, verb: &str, args: &[&'a str], o: &Options) -> Result<Self> {
        let routes = obj == "route";
        let neigh = obj == "neighbor";
        let links = matches!(obj, "link" | "address");
        let get = verb == "get";
        let mut q = Self {
            obj,
            family: o.family,
            stats: obj == "stats" || (links && o.stats > 0),
            ..Default::default()
        };
        if o.family == 1 && (routes || neigh) {
            return fail("Unsupported family for this object");
        }
        if o.stats > 0 && !q.stats {
            return fail("Statistics unavailable for this object");
        }
        let mut words = args.iter();
        let mut all = false;
        while let Some(&key) = words.next() {
            match key {
                "dev" | "oif" if key == "dev" || routes => {
                    if q.dev.replace(take(&mut words)?).is_some() {
                        return syntax("Duplicate device");
                    }
                }
                "up" | "down" if links => {
                    if q.up.replace(key == "up").is_some() {
                        return syntax("Conflicting link states");
                    }
                }
                "scope" if obj == "address" || routes && !get => {
                    q.scope = match take(&mut words)? {
                        "host" | "254" => Some("host"),
                        "link" | "253" => Some("link"),
                        "global" | "universe" | "0" => Some("global"),
                        "all" => None,
                        _ => return fail("Unsupported scope"),
                    }
                }
                "type" if links => {
                    let t = take(&mut words)?;
                    if !matches!(t, "loopback" | "ether" | "ppp" | "bridge") {
                        return fail("Unavailable Darwin link type");
                    }
                    q.typ = Some(t)
                }
                "table" if routes && !get => match take(&mut words)? {
                    "all" => all = true,
                    "local" => q.local = true,
                    _ => return fail("Linux routing table unavailable"),
                },
                "via" if routes && !get => q.via = Some(Prefix::parse(take(&mut words)?)?),
                "nud" if neigh && !get => {
                    if take(&mut words)? != "all" {
                        return fail("Neighbor state unavailable on Darwin");
                    }
                }
                "proxy" if neigh => q.proxy = true,
                "to" if obj == "address" => q.prefix = Some(Prefix::parse(take(&mut words)?)?),
                _ if routes || neigh => {
                    if q.prefix.is_some() || q.default_only {
                        return syntax("Duplicate destination");
                    }
                    let mut dst = if key == "to" { take(&mut words)? } else { key };
                    if routes && !get && matches!(dst, "root" | "match" | "exact") {
                        q.mode = dst;
                        dst = take(&mut words)?;
                    }
                    if dst == "default" && routes && !get {
                        q.default_only = true;
                    } else {
                        let p = Prefix::parse(dst)?;
                        if get {
                            if dst.contains('/') {
                                return fail("A single destination is required");
                            }
                            if routes && !matches!(dst, "127.0.0.1" | "::1") {
                                return fail("route get restricted to 127.0.0.1 and ::1");
                            }
                            q.target = Some(p.0);
                        }
                        q.prefix = Some(p);
                    }
                }
                _ if links && q.dev.is_none() => q.dev = Some(key),
                _ => return fail(&format!("Unsupported selector: {key}")),
            }
        }
        if get && (q.target.is_none() || neigh && q.dev.is_none()) {
            return fail("Missing destination or device");
        }
        if let Some(p) = q.prefix.or(q.via) {
            let family = if p.0.is_ipv4() { 4 } else { 6 };
            if q.family != 0 && q.family != family {
                return fail("Conflicting protocol family");
            }
            q.family = family;
        }
        if routes && !all && q.family == 0 {
            q.family = 4
        }
        Ok(q)
    }

    pub fn index(&self, s: &State) -> Result<Option<u32>> {
        self.dev
            .map(|d| {
                s.named(d)
                    .map(|l| l.index)
                    .ok_or((1, format!("Device \"{d}\" does not exist.\n")))
            })
            .transpose()
    }
    pub fn link_ok(&self, l: &Record) -> bool {
        self.up.is_none_or(|up| up == (l.flags & 1 != 0))
            && self.typ.is_none_or(|t| Some(t) == l.link_type())
    }
    pub fn restrict_addr(&self) -> bool {
        self.family >= 4 || self.prefix.is_some() || self.scope.is_some()
    }
    pub fn row_ok(&self, r: &Record) -> bool {
        if self.family != 0 && self.family != r.family && !(self.family == 1 && r.family == 0) {
            return false;
        }
        if self.scope.is_some_and(|x| x != r.scope()) {
            return false;
        }
        if self.local && r.flags & 0x200000 == 0 && !r.ip().is_loopback() {
            return false;
        }
        if self.proxy && r.flags & 0x8000000 == 0 {
            return false;
        }
        if self.default_only && r.prefix != 0 {
            return false;
        }
        if self
            .via
            .is_some_and(|p| r.aux == 0 || !p.contains(r.other()))
        {
            return false;
        }
        let Some(p) = self.prefix else { return true };
        if r.kind != 4 {
            return p.contains(r.ip());
        }
        if r.prefix == u32::MAX {
            return false;
        }
        match (self.mode, self.target) {
            (_, Some(_)) => {
                r.flags & 1 != 0
                    && r.flags & (0x8 | 0x1000 | 0x2000000 | 0x20000000) == 0
                    && Prefix(r.ip(), r.prefix).contains(p.0)
            }
            ("match", _) => r.prefix <= p.1 && Prefix(r.ip(), r.prefix).contains(p.0),
            ("root", _) => r.prefix >= p.1 && p.contains(r.ip()),
            _ => r.prefix == p.1 && p.contains(r.ip()),
        }
    }

    pub fn select<'s>(&self, s: &'s State, id: Option<u32>) -> Result<Vec<&'s Record>> {
        let kind = match self.obj {
            "route" => 4,
            "neighbor" => 5,
            "maddress" => 6,
            _ => 2,
        };
        let mut rows: Vec<_> = s
            .rows
            .iter()
            .filter(|r| r.kind == kind && id.is_none_or(|v| v == r.index) && self.row_ok(r))
            .collect();
        if kind == 5 {
            rows.retain(|r| {
                !r.ip().is_loopback()
                    && !r.ip().is_multicast()
                    && s.link(r.index).is_some_and(|l| l.flags & 8 == 0)
                    && !s
                        .rows
                        .iter()
                        .any(|a| a.kind == 2 && a.index == r.index && a.ip() == r.ip())
            });
        }
        if self.target.is_some() {
            if kind == 4 {
                // All equal best paths are retained. No query is ever sent to the kernel.
                rows.retain(|r| s.link(r.index).is_some_and(|l| l.flags & 8 != 0));
                if let Some(best) = rows.iter().map(|r| r.prefix).max() {
                    rows.retain(|r| r.prefix == best)
                }
            }
            if rows.is_empty() {
                return fail("No matching entry in passive snapshot");
            }
        }
        Ok(rows)
    }
}
