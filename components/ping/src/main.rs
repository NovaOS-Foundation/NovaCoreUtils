// SPDX-License-Identifier: BSD-3-Clause
mod darwin;
mod engine;
mod options;
#[cfg(test)]
#[path = "../tests/unit.rs"]
mod unit;

use std::io::{self, Write};
use std::process::ExitCode;
type Result<T> = std::result::Result<T, (u8, String)>;

#[derive(Default)]
struct Output {
    name: String,
    failed: bool,
}
impl Output {
    fn out(&mut self, s: &str) {
        let mut out = io::stdout().lock();
        if out
            .write_all(s.as_bytes())
            .and_then(|_| out.flush())
            .is_err()
        {
            self.failed = true;
        }
    }
    fn err(&mut self, s: &str) {
        if io::stderr().write_all(s.as_bytes()).is_err() {
            self.failed = true
        }
    }
    fn warn(&mut self, s: &str) {
        self.err(&format!("{}: {s}\n", self.name))
    }
}
fn main() -> ExitCode {
    let mut args = std::env::args_os().map(|s| s.to_string_lossy().into_owned());
    let mut io = Output {
        name: args.next().unwrap_or_else(|| "ping".into()),
        failed: false,
    };
    let ptr = std::env::var("IPUTILS_PING_PTR_LOOKUP").as_deref() == Ok("0");
    let posix = std::env::var_os("POSIXLY_CORRECT").is_some();
    let code = match darwin::signals()
        .and_then(|_| options::parse(&args.collect::<Vec<_>>(), &mut io, ptr, posix))
        .and_then(|opt| darwin::run(&opt, &mut io))
    {
        Ok(code) => code,
        Err((code, msg)) => {
            if !msg.is_empty() {
                io.warn(&msg)
            }
            code
        }
    };
    if io.failed {
        io.warn("write error");
        ExitCode::FAILURE
    } else {
        code.into()
    }
}
