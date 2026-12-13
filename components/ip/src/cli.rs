// SPDX-License-Identifier: GPL-2.0-or-later
use crate::{fail, syntax, Result};
use std::io::IsTerminal;
include!("../upstream/dispatch.rs");
pub const HELP: &str = include_str!("../upstream/usage.txt");
pub const VERSION: &str = "ip utility, iproute2-7.3.0 (NovaOS macOS arm64, read-only)\n";
#[derive(Default, Debug)]
pub struct Options {
    pub family: u32,
    pub brief: bool,
    pub one: bool,
    pub json: bool,
    pub pretty: bool,
    pub color: bool,
    pub human: bool,
    pub iec: bool,
    pub numeric: bool,
    pub stats: usize,
    pub detail: usize,
    pub batch: Option<String>,
    pub force: bool,
}
fn pick<'a>(token: &str, table: &[(&'a str, bool)]) -> Option<&'a str> {
    table
        .iter()
        .find(|(s, exact)| {
            !token.is_empty()
                && if *exact {
                    *s == token
                } else {
                    s.starts_with(token)
                }
        })
        .map(|p| p.0)
}
pub fn options<'a>(args: &mut &'a [&'a str]) -> Result<Options> {
    let mut o = Options::default();
    let mut blocked = None;
    while let Some(&raw) = args.first() {
        if !raw.starts_with('-') {
            break;
        }
        *args = &args[1..];
        if raw == "--" {
            break;
        }
        let arg = if raw.starts_with("--") {
            &raw[1..]
        } else {
            raw
        };
        let (key, value) = arg.split_once('=').unwrap_or((arg, ""));
        let opt = pick(key, &OPTIONS[1..]).unwrap_or("");
        let unknown = || {
            (
                255,
                format!("Option \"{arg}\" is unknown, try \"ip -help\".\n"),
            )
        };
        if key != arg && opt != "-color" {
            return Err(unknown());
        }
        let mut next = |what: &str| {
            let Some((&word, tail)) = args.split_first() else {
                return Err((
                    255,
                    if what.is_empty() {
                        "Command line is not complete. Try option \"help\"\n".into()
                    } else {
                        format!("Error: argument \"{what}\" is required\n")
                    },
                ));
            };
            *args = tail;
            Ok(word)
        };
        match opt {
            "-help" => return Err((255, HELP.into())),
            "-Version" => return Err((0, VERSION.into())),
            "-json" => o.json = true,
            "-pretty" => o.pretty = true,
            "-brief" => o.brief = true,
            "-oneline" => o.one = true,
            "-details" => o.detail += 1,
            "-stats" | "-statistics" => o.stats += 1,
            "-human-readable" => o.human = true,
            "-iec" => o.iec = true,
            "-Numeric" => o.numeric = true,
            "-force" => o.force = true,
            "-batch" => o.batch = Some(next("batch file")?.into()),
            "-loops" => {
                next("loop count")?;
                blocked = Some("loops");
            }
            "-rcvbuf" => {
                let v = next("rcvbuf size")?;
                let valid = if let Some(h) = v.strip_prefix("0x") {
                    u32::from_str_radix(h, 16).is_ok()
                } else {
                    v.parse::<u32>().is_ok()
                };
                if !valid {
                    return syntax(&format!("Invalid rcvbuf size '{v}'"));
                }
                blocked = Some("rcvbuf");
            }
            "-netns" => {
                next("")?;
                return fail("Network namespaces are unavailable on Darwin");
            }
            "-resolve" => return fail("Name resolution is disabled"),
            "-timestamp" | "-tshort" | "-all" | "-echo" => blocked = Some(opt),
            "-color" => {
                o.color = match value {
                    "" | "always" => true,
                    "auto" => std::io::stdout().is_terminal(),
                    "never" => false,
                    _ => return Err(unknown()),
                }
            }
            "-family" => {
                o.family = match next("family type")? {
                    "inet" => 4,
                    "inet6" => 6,
                    "link" => 1,
                    "bridge" => 2,
                    "mpls" => 3,
                    "help" => return Err((255, HELP.into())),
                    x => {
                        return syntax(&format!(
                            "Error: argument \"{x}\" is wrong: invalid protocol family"
                        ))
                    }
                }
            }
            "-4" => o.family = 4,
            "-6" => o.family = 6,
            "-0" => o.family = 1,
            "-M" => o.family = 3,
            "-B" => o.family = 2,
            _ => return Err(unknown()),
        }
    }
    if let Some(x) = blocked {
        return fail(&format!("Option {x} unavailable on Darwin"));
    }
    if matches!(o.family, 2 | 3) {
        return fail("Unsupported protocol family on Darwin");
    }
    Ok(o)
}
pub fn object(token: &str) -> Option<(&'static str, &'static [(&'static str, bool)])> {
    OBJECTS
        .iter()
        .find(|row| !token.is_empty() && row.0.starts_with(token))
        .map(|row| (row.1, row.2))
}
pub fn command<'a>(name: &str, args: &mut &'a [&'a str]) -> Result<(&'static str, &'static str)> {
    let Some((obj, cmds)) = object(name) else {
        return Err((
            1,
            format!("Object \"{name}\" is unknown, try \"ip help\".\n"),
        ));
    };
    if obj == "help" {
        return Err((255, HELP.into()));
    }
    let verb = if let Some((&first, rest)) = args.split_first() {
        let Some(v) = pick(first, cmds) else {
            return syntax(&format!(
                "Command \"{first}\" is unknown, try \"ip {obj} help\"."
            ));
        };
        *args = rest;
        v
    } else {
        "default"
    };
    Ok((obj, verb))
}
pub fn admit(obj: &str, verb: &str) -> Result<()> {
    let supported = matches!(
        obj,
        "address" | "link" | "route" | "neighbor" | "maddress" | "stats"
    );
    if verb == "help" {
        let mode = if supported {
            "passive show"
        } else {
            "unavailable"
        };
        return syntax(&format!(
            "ip {obj}: {mode} on Darwin. Administration disabled."
        ));
    }
    if !supported {
        return fail(&format!("ip {obj}: unavailable on Darwin"));
    }
    if matches!(verb, "default" | "show" | "list" | "lst")
        || (verb == "get" && matches!(obj, "route" | "neighbor"))
    {
        Ok(())
    } else {
        fail(&format!("ip {obj} {verb}: unavailable (read-only Darwin)"))
    }
}
