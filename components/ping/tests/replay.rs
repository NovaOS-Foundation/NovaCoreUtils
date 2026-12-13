// SPDX-License-Identifier: BSD-3-Clause
#![allow(dead_code)]
#[path = "../src/engine.rs"]
mod engine;
#[path = "../src/options.rs"]
mod options;
use engine::Stats;
use options::Options;
type Result<T> = std::result::Result<T, (u8, String)>;
struct Output {
    name: String,
}
impl Output {
    fn out(&mut self, s: &str) {
        print!("{s}")
    }
    fn err(&mut self, s: &str) {
        eprint!("{s}")
    }
    fn warn(&mut self, s: &str) {
        eprintln!("{s}")
    }
}
fn main() -> std::process::ExitCode {
    let args: Vec<_> = std::env::args().collect();
    let mut o = Options::new();
    o.flags.extend(args[1].chars());
    if o.has('v') {
        o.id = Some(42)
    }
    o.size = args[2].parse().unwrap();
    o.deadline = args[3].parse::<u64>().unwrap() * 1_000_000;
    o.count = args[4].parse().unwrap();
    let mut stats = Stats::default();
    for token in &args[5..] {
        let suffix = &token[1..];
        match token.as_bytes()[0] {
            b'S' => stats.record(suffix.parse().unwrap(), 0).unwrap(),
            b'E' => assert!(stats.error(suffix.parse().unwrap())),
            b'Q' => eprint!("{}", stats.snapshot(&o)),
            b'R' | b'B' => {
                let p: Vec<u64> = suffix.split(',').map(|x| x.parse().unwrap()).collect();
                print!(
                    "{}",
                    stats
                        .reply(
                            &o,
                            p[0] as u16,
                            p[2] as usize,
                            64,
                            "127.0.0.1",
                            p[1],
                            token.starts_with('B')
                        )
                        .unwrap()
                )
            }
            _ => panic!(),
        }
    }
    let (text, status) = stats.finish(&o, "127.0.0.1");
    print!("{text}");
    status.into()
}
