// SPDX-License-Identifier: GPL-2.0-or-later
use crate::{
    fail,
    model::{Record, State},
    Result,
};
use std::ffi::c_void;
unsafe extern "C" {
    fn snapshot(state: *mut c_void, mode: i32) -> i32;
}

// C invokes this synchronously, with one initialized stack record. No pointer
// survives the callback. ENOMEM and EINVAL are returned to the producer.
#[no_mangle]
unsafe extern "C" fn collect(ctx: *mut State, ptr: *const Record) -> i32 {
    let (state, r) = unsafe { (&mut *ctx, &*ptr) };
    if r.len > 255 || !matches!(r.family, 0 | 4 | 6) {
        return 22;
    }
    let v = match r.kind {
        1 => &mut state.links,
        3 => &mut state.stats,
        2 | 4..=6 => &mut state.rows,
        _ => return 22,
    };
    if v.try_reserve(1).is_err() {
        return 12;
    }
    v.push(r.clone());
    0
}

pub fn read(object: &str, stats: bool) -> Result<State> {
    let mut s = State::default();
    let more = match object {
        "route" => 4,
        "neighbor" => 5,
        "maddress" => 6,
        _ if stats => 3,
        _ => 0,
    };
    for mode in [1, more] {
        if mode == 0 {
            continue;
        }
        let rc = unsafe { snapshot((&mut s as *mut State).cast(), mode) };
        if rc != 0 {
            return fail(&format!(
                "Cannot read Darwin {object}: {}",
                std::io::Error::from_raw_os_error(rc)
            ));
        }
    }
    s.check(more == 3)?;
    if more != 0 {
        let mut after = State::default();
        let rc = unsafe { snapshot((&mut after as *mut State).cast(), 1) };
        if rc != 0
            || after.links.len() != s.links.len()
            || s.links.iter().any(|l| {
                after
                    .link(l.index)
                    .is_none_or(|a| a.name() != l.name() || a.typ != l.typ || a.mac() != l.mac())
            })
        {
            return fail("Interface identity changed during read");
        }
    }
    Ok(s)
}
