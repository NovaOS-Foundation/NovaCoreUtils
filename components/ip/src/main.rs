// SPDX-License-Identifier: GPL-2.0-or-later
mod cli;
mod model;
mod native;
#[cfg(test)]
#[path = "../tests/offline.rs"]
mod offline;
mod render;
mod select;
use cli::Options;
use std::io::{self, BufRead, Read, Write};
type Result<T> = std::result::Result<T, (u8, String)>;
fn fail<T>(s: &str) -> Result<T> {
    Err((1, format!("{s}\n")))
}
fn syntax<T>(s: &str) -> Result<T> {
    Err((255, format!("{s}\n")))
}
fn output(s: &str) -> Result<()> {
    io::stdout()
        .lock()
        .write_all(s.as_bytes())
        .map_err(|e| (1, format!("Write failed: {e}\n")))
}
fn command<'a>(name: &str, mut args: &'a [&'a str], o: &Options) -> Result<()> {
    let (obj, verb) = cli::command(name, &mut args)?;
    cli::admit(obj, verb)?;
    let q = select::Query::parse(obj, verb, args, o)?;
    let s = native::read(obj, q.stats)?;
    output(&render::render(&q, &s, o)?)
}

fn split(mut s: &str) -> Result<Vec<&str>> {
    let mut words = vec![];
    if s.contains('\0') {
        return fail("NUL in batch input");
    }
    loop {
        s = s.trim_start_matches([' ', '\t', '\r', '\n']);
        if s.is_empty() {
            return Ok(words);
        }
        if words.len() >= 511 {
            return fail("Too many arguments to command");
        }
        if let Some(quote @ ('\'' | '"')) = s.chars().next() {
            let Some((word, tail)) = s[1..].split_once(quote) else {
                return fail("Unterminated quoted string");
            };
            words.push(word);
            s = tail;
        } else {
            let end = s.find([' ', '\t', '\r', '\n']).unwrap_or(s.len());
            words.push(&s[..end]);
            s = &s[end..];
        }
    }
}

fn batch(file: &str, mut input: impl BufRead, o: &Options) -> Result<()> {
    let mut number = 0u64;
    let mut failed = false;
    let mut line = String::new();
    // Bound a logical line, including continuations, independently of total file size.
    const MAX: u64 = 1024 * 1024;
    loop {
        let start = line.len();
        let n = (&mut input)
            .take(MAX + 1 - start as u64)
            .read_line(&mut line)
            .map_err(|e| (1, format!("Batch read failed: {e}\n")))?;
        if n == 0 {
            if start > 0 {
                return fail("Missing continuation line");
            }
            break;
        }
        if line.len() as u64 > MAX {
            return fail("Batch command exceeds 1 MiB");
        }
        number += 1;
        if let Some(pos) = line.find('#') {
            line.truncate(pos)
        }
        if line.ends_with("\\\n") {
            line.truncate(line.len() - 2);
            continue;
        }
        let words = split(&line)?;
        if let Some((name, rest)) = words.split_first() {
            if let Err((_, msg)) = command(name, rest, o) {
                let _ = writeln!(io::stderr(), "{msg}Command failed {file}:{number}");
                failed = true;
                if !o.force {
                    break;
                }
            }
        }
        line.clear()
    }
    if failed {
        Err((1, String::new()))
    } else {
        Ok(())
    }
}
fn run() -> Result<()> {
    let args: Vec<_> = std::env::args_os()
        .map(|x| {
            x.into_string()
                .map_err(|_| (1, "Invalid UTF-8 argument\n".into()))
        })
        .collect::<Result<_>>()?;
    let words: Vec<_> = args.iter().skip(1).map(String::as_str).collect();
    let mut rest = words.as_slice();
    let o = cli::options(&mut rest)?;
    if let Some(file) = o.batch.as_deref() {
        if file == "-" {
            return batch(file, io::stdin().lock(), &o);
        }
        use std::os::unix::fs::OpenOptionsExt;
        // O_NOFOLLOW | O_NONBLOCK on Darwin. Reject special files.
        let f = std::fs::OpenOptions::new()
            .read(true)
            .custom_flags(0x100 | 4)
            .open(file)
            .map_err(|e| (1, format!("Cannot open file \"{file}\" for reading: {e}\n")))?;
        if !f.metadata().is_ok_and(|m| m.is_file()) {
            return fail("Expected a regular batch file");
        }
        return batch(file, io::BufReader::new(f), &o);
    }
    let base = args
        .first()
        .and_then(|v| v.rsplit('/').next())
        .unwrap_or("ip");
    if let Some(obj) = base.get(2..).filter(|s| cli::object(s).is_some()) {
        return command(obj, rest, &o);
    }
    if let Some((name, args)) = rest.split_first() {
        command(name, args, &o)
    } else {
        Err((255, cli::HELP.into()))
    }
}
fn main() -> std::process::ExitCode {
    match run() {
        Ok(()) => 0.into(),
        Err((0, msg)) => {
            if output(&msg).is_ok() {
                0.into()
            } else {
                1.into()
            }
        }
        Err((code, msg)) => {
            let _ = io::stderr().write_all(msg.as_bytes());
            code.into()
        }
    }
}
