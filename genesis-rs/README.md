# genesis-rs

Rust physics kernel for Genesis-Core (hover momentum theory), with:

- strict `f64` math
- JSON-ready serde structs
- explicit physics feasibility output
- advanced extension: forward-flight drag + profile power term
- optional `wasm` feature (`wasm-bindgen`) for browser embedding

## Run tests

```bash
cargo test
```

## Advanced aerodynamic extension

`DroneDesignInput` now supports optional forward-flight fields:

- `forward_speed_kmh`
- `drag_coefficient`
- `frontal_area_m2`
- `profile_power_factor`

The solver keeps hover momentum theory as the baseline, then adds:

- lateral wind multiplier on induced power
- translational drag power (`~ v^3`)
- rotor profile/parasitic fraction of induced baseline

Set `forward_speed_kmh = 0` to recover near-hover behavior.
