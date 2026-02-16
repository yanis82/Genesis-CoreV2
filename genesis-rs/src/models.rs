use serde::{Deserialize, Serialize};

#[cfg(feature = "wasm")]
use wasm_bindgen::prelude::*;

#[cfg_attr(feature = "wasm", wasm_bindgen)]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct EnvironmentSpec {
    pub air_density_kg_m3: f64,
    pub wind_speed_kmh: f64,
    pub temperature_c: f64,
}

impl Default for EnvironmentSpec {
    fn default() -> Self {
        Self {
            air_density_kg_m3: 1.225,
            wind_speed_kmh: 0.0,
            temperature_c: 20.0,
        }
    }
}

#[cfg_attr(feature = "wasm", wasm_bindgen)]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DroneDesignInput {
    pub num_rotors: u32,
    pub prop_diameter_inch: f64,
    pub battery_wh: f64,
    pub frame_mass_kg: f64,
    pub payload_mass_kg: f64,
    pub target_autonomy_min: f64,
    pub system_efficiency: f64,
    pub battery_energy_density_wh_kg: f64,
    pub usable_battery_fraction: f64,
    pub wind_resistance_kmh: f64,
    #[serde(default = "default_forward_speed_kmh")]
    pub forward_speed_kmh: f64,
    #[serde(default = "default_drag_coefficient")]
    pub drag_coefficient: f64,
    #[serde(default = "default_frontal_area_m2")]
    pub frontal_area_m2: f64,
    #[serde(default = "default_profile_power_factor")]
    pub profile_power_factor: f64,
    pub environment: EnvironmentSpec,
}

fn default_forward_speed_kmh() -> f64 {
    0.0
}

fn default_drag_coefficient() -> f64 {
    1.05
}

fn default_frontal_area_m2() -> f64 {
    0.04
}

fn default_profile_power_factor() -> f64 {
    0.10
}

impl Default for DroneDesignInput {
    fn default() -> Self {
        Self {
            num_rotors: 4,
            prop_diameter_inch: 10.0,
            battery_wh: 180.0,
            frame_mass_kg: 1.2,
            payload_mass_kg: 1.0,
            target_autonomy_min: 20.0,
            system_efficiency: 0.78,
            battery_energy_density_wh_kg: 270.0,
            usable_battery_fraction: 0.85,
            wind_resistance_kmh: 35.0,
            forward_speed_kmh: default_forward_speed_kmh(),
            drag_coefficient: default_drag_coefficient(),
            frontal_area_m2: default_frontal_area_m2(),
            profile_power_factor: default_profile_power_factor(),
            environment: EnvironmentSpec::default(),
        }
    }
}

#[cfg_attr(feature = "wasm", wasm_bindgen)]
#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct DronePhysicsResult {
    pub feasible: bool,
    pub flight_time_min: f64,
    pub total_mass_kg: f64,
    pub power_required_w: f64,
    pub thrust_required_n: f64,
    pub disk_area_m2: f64,
    pub reason: String,
}
