// SPDX-License-Identifier: GPL-2.0-or-later
use crate::{
    cli::Options,
    model::{Record, State},
    select::Query,
    Result,
};
use std::fmt::Write;

enum Json {
    Text(String),
    Num(u64),
    List(Vec<Json>),
    Obj(Vec<(&'static str, Json)>),
}
use Json::*;
fn text(s: impl ToString) -> Json {
    Text(s.to_string())
}
fn quoted(out: &mut String, s: &str) {
    out.push('"');
    for c in s.chars() {
        match c {
            '"' | '\\' => {
                out.push('\\');
                out.push(c)
            }
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            '\0'..='\u{1f}' => write!(out, "\\u{:04x}", c as u32).unwrap(),
            _ => out.push(c),
        }
    }
    out.push('"');
}
impl Json {
    fn write(&self, out: &mut String, pretty: bool, level: usize) {
        let newline = |buf: &mut String, n| {
            if pretty {
                buf.push('\n');
                buf.push_str(&"    ".repeat(n))
            }
        };
        match self {
            Text(s) => quoted(out, s),
            Num(n) => write!(out, "{n}").unwrap(),
            _ => {
                let (open, close, len) = match self {
                    List(v) => ('[', ']', v.len()),
                    Obj(v) => ('{', '}', v.len()),
                    _ => unreachable!(),
                };
                out.push(open);
                if pretty && open == '[' {
                    out.push(' ')
                }
                for i in 0..len {
                    if i != 0 {
                        out.push(',')
                    }
                    if open == '{' {
                        newline(out, level + 1);
                    }
                    match self {
                        List(v) => v[i].write(out, pretty, level + 1),
                        Obj(v) => {
                            quoted(out, v[i].0);
                            out.push(':');
                            if pretty {
                                out.push(' ')
                            }
                            v[i].1.write(out, pretty, level + 1)
                        }
                        _ => unreachable!(),
                    }
                }
                if len > 0 {
                    if open == '{' {
                        newline(out, level)
                    } else if pretty {
                        out.push(' ')
                    }
                }
                out.push(close);
            }
        }
    }
}

fn family(r: &Record) -> &'static str {
    match r.family {
        4 => "inet",
        6 => "inet6",
        _ => "link",
    }
}
fn scope(r: &Record, o: &Options) -> &'static str {
    if !o.numeric {
        return r.scope();
    }
    match r.scope() {
        "link" => "253",
        "host" => "254",
        _ => "0",
    }
}
fn addr_json(r: &Record, o: &Options) -> Json {
    let mut x = vec![("family", text(family(r))), ("local", text(r.ip()))];
    if r.aux == 1 {
        x.push(("peer", text(r.other())))
    }
    if r.prefix != u32::MAX {
        x.push(("prefixlen", Num(r.prefix.into())))
    }
    if r.aux == 2 {
        x.push(("broadcast", text(r.other())))
    }
    x.push(("scope", text(scope(r, o))));
    Obj(x)
}
fn paint(s: impl ToString, color: u32, o: &Options) -> String {
    if o.color {
        format!("\x1b[{color}m{}\x1b[0m", s.to_string())
    } else {
        s.to_string()
    }
}
fn addr_text(r: &Record, o: &Options) -> String {
    let mut x = paint(r.ip(), if r.family == 4 { 35 } else { 34 }, o);
    if r.aux == 1 {
        write!(x, " peer {}", r.other()).unwrap()
    }
    if r.prefix != u32::MAX {
        write!(x, "/{}", r.prefix).unwrap()
    }
    if !o.brief {
        if r.aux == 2 {
            write!(x, " brd {}", r.other()).unwrap()
        }
        write!(x, " scope {}", scope(r, o)).unwrap()
    }
    x
}
fn amount(v: u64, o: &Options) -> String {
    if !o.human {
        return v.to_string();
    }
    let step = if o.iec { 1024u128 } else { 1000 };
    let mut unit = 1u128;
    let mut i = 0;
    while u128::from(v) >= unit * step {
        unit *= step;
        i += 1
    }
    if i == 0 {
        return v.to_string();
    }
    let tenth = (u128::from(v) * 10 + unit / 2) / unit;
    format!(
        "{}.{:01}{}{}",
        tenth / 10,
        tenth % 10,
        ["", "K", "M", "G", "T", "P", "E"][i],
        if o.iec { "i" } else { "" }
    )
}

fn interfaces(
    q: &Query,
    s: &State,
    o: &Options,
    id: Option<u32>,
    rows: &[&Record],
    out: &mut String,
    items: &mut Vec<Json>,
) {
    let sep = if o.one { "\\" } else { "\n" };
    let addresses = q.obj == "address" && q.family != 1;
    for l in &s.links {
        if id.is_some_and(|x| x != l.index) || !q.link_ok(l) {
            continue;
        }
        let addrs: Vec<_> = rows
            .iter()
            .filter(|a| a.index == l.index)
            .copied()
            .collect();
        if addresses && addrs.is_empty() && q.restrict_addr() {
            continue;
        }
        let flags = l.flags();
        let state = if l.flags & 1 != 0 { "UP" } else { "DOWN" };
        let stats = s.stats.iter().find(|r| r.index == l.index);
        let keys = [
            ["bytes", "packets", "errors", "dropped", "multicast"],
            ["bytes", "packets", "errors", "collisions", "multicast"],
        ];
        let count = if o.stats > 1 || o.detail > 0 { 5 } else { 4 };
        if o.json {
            let mut x = Vec::new();
            if !o.brief {
                x.push(("ifindex", Num(l.index.into())))
            }
            x.push(("ifname", text(l.name())));
            if !o.brief || !addresses {
                x.push(("flags", List(flags.into_iter().map(text).collect())));
                if l.aux != 0 {
                    x.push(("mtu", Num(l.mtu.into())))
                }
                if let Some(t) = l.link_type() {
                    x.push(("link_type", text(t)))
                }
                if let Some(hw) = l.mac() {
                    x.push(("address", text(hw)))
                }
            }
            if o.detail > 0 {
                x.push(("darwin_type", Num(l.typ.into())));
                x.push(("darwin_flags", Num(l.flags.into())));
            }
            if addresses {
                x.push((
                    "addr_info",
                    List(addrs.iter().map(|r| addr_json(r, o)).collect()),
                ))
            }
            if let Some(st) = stats {
                let side = |n: usize| {
                    Obj((0..count)
                        .map(|k| (keys[n][k], Num(st.counters[n * 5 + k])))
                        .collect())
                };
                x.push(("stats64", Obj(vec![("rx", side(0)), ("tx", side(1))])));
            }
            items.push(Obj(x));
            continue;
        }
        let name = paint(l.name(), 36, o);
        if o.brief {
            write!(out, "{name:<16} {state:<14}").unwrap();
            if addresses {
                for a in &addrs {
                    write!(out, " {}", addr_text(a, o)).unwrap()
                }
            } else {
                if let Some(hw) = l.mac() {
                    write!(out, " {hw}").unwrap()
                }
                write!(out, " <{}>", flags.join(",")).unwrap()
            }
        } else {
            if !o.one || !addresses {
                write!(out, "{}: {name}: <{}>", l.index, flags.join(",")).unwrap();
                if l.aux != 0 {
                    write!(out, " mtu {}", l.mtu).unwrap()
                }
                if o.detail > 0 {
                    write!(out, " darwin_type {} flags {:#x}", l.typ, l.flags).unwrap()
                }
                if o.family == 0 || !addresses {
                    if let Some(t) = l.link_type() {
                        write!(out, "{sep}    link/{t}").unwrap()
                    } else {
                        write!(out, "{sep}    link/ift-{}", l.typ).unwrap()
                    }
                    if let Some(hw) = l.mac() {
                        write!(out, " {hw}").unwrap()
                    }
                }
            }
            for (i, a) in addrs.iter().enumerate().filter(|_| addresses) {
                if o.one {
                    if i != 0 {
                        out.push('\n')
                    }
                    write!(out, "{}: {name}    ", l.index).unwrap()
                } else {
                    out.push_str("\n    ")
                }
                write!(out, "{} {}", family(a), addr_text(a, o)).unwrap()
            }
            if addresses && o.one && addrs.is_empty() {
                continue;
            }
        }
        if let Some(st) = stats {
            for (side, label) in ["RX", "TX"].iter().enumerate() {
                write!(out, "{sep}    {label}:").unwrap();
                for j in 0..count {
                    write!(
                        out,
                        " {} {}",
                        keys[side][j],
                        amount(st.counters[5 * side + j], o)
                    )
                    .unwrap();
                }
            }
        }
        out.push('\n');
    }
}

fn tables(
    q: &Query,
    s: &State,
    o: &Options,
    rows: &[&Record],
    out: &mut String,
    items: &mut Vec<Json>,
) {
    for r in rows {
        let mut x = Vec::new();
        let mut line = String::new();
        let dev = s.link(r.index);
        if r.kind == 6 {
            let Some(value) = (if r.family == 0 {
                r.mac()
            } else {
                Some(r.ip().to_string())
            }) else {
                continue;
            };
            x.push(("family", text(family(r))));
            x.push(("address", text(&value)));
            write!(line, "{} {}", family(r), value).unwrap();
        } else {
            let mut dst = r.ip().to_string();
            if r.kind == 4 {
                if let Some(target) = q.target {
                    dst = target.to_string()
                } else if r.prefix == 0 && r.ip().is_unspecified() {
                    dst = "default".into()
                } else if r.prefix != u32::MAX && r.prefix != if r.family == 4 { 32 } else { 128 } {
                    write!(dst, "/{}", r.prefix).unwrap()
                }
                let typ = if r.flags & 0x1000 != 0 {
                    Some("blackhole")
                } else if r.flags & 8 != 0 {
                    Some("unreachable")
                } else if r.flags & 0x200000 != 0 {
                    Some("local")
                } else {
                    None
                };
                if let Some(t) = typ {
                    x.push(("type", text(t)));
                    write!(line, "{t} ").unwrap()
                }
            }
            x.push(("dst", text(&dst)));
            line.push_str(&dst);
            if r.kind == 4 && r.aux == 1 {
                x.push(("gateway", text(r.other())));
                write!(line, " via {}", r.other()).unwrap()
            }
        }
        if let Some(l) = dev {
            x.push(("dev", text(l.name())));
            write!(line, " dev {}", paint(l.name(), 36, o)).unwrap()
        }
        if r.kind == 5 {
            if let Some(hw) = r.mac() {
                x.push(("lladdr", text(&hw)));
                write!(line, " lladdr {hw}").unwrap()
            }
        } else if r.kind == 4 && r.mtu != 0 {
            x.push(("mtu", Num(r.mtu.into())));
            write!(line, " mtu {}", r.mtu).unwrap()
        }
        if o.detail > 0 && r.kind != 6 {
            x.push(("darwin_flags", Num(r.flags.into())));
            write!(line, " darwin_flags {:#x}", r.flags).unwrap();
            if r.kind == 4 {
                x.push(("derived_scope", text(scope(r, o))));
                write!(line, " derived_scope {}", scope(r, o)).unwrap()
            }
        }
        if q.target.is_some() && r.kind == 4 {
            x.push(("lookup", text("snapshot")));
            line.push_str(" lookup snapshot");
        }
        if o.json {
            items.push(Obj(x))
        } else {
            writeln!(out, "{line}").unwrap()
        }
    }
}
pub fn render(q: &Query, s: &State, o: &Options) -> Result<String> {
    let id = q.index(s)?;
    let rows = q.select(s, id)?;
    let mut out = String::new();
    let mut items = Vec::new();
    if matches!(q.obj, "link" | "address" | "stats") {
        interfaces(q, s, o, id, &rows, &mut out, &mut items)
    } else {
        tables(q, s, o, &rows, &mut out, &mut items)
    }
    if o.json {
        List(items).write(&mut out, o.pretty, 0);
        out.push('\n')
    }
    Ok(out)
}
