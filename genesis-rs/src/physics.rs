use crate::models::{DroneDesignInput, DronePhysicsResult};
use thiserror::Error;

pub const GRAVITY: f64 = 9.80665;

#[derive(Debug, Error)]
pub enum PhysicsError {
    #[error("invalid parameter: {0}")]
    InvalidParameter(&'static str),
}

fn induced_power_w(thrust_n: f64, air_density: f64, disk_area_m2: f64) -> f64 {
    (thrust_n.powi(3) / (2.0 * air_density * disk_area_m2)).sqrt()
}

fn wind_power_multiplier(wind_speed_kmh: f64, wind_resistance_kmh: f64) -> f64 {
    if wind_speed_kmh <= 0.0 {
        return 1.0;
    }

    // Conservative extra-load proxy for hover under lateral wind.
    // Ratio>1 means mission wind exceeds nominal design resistance.
    let ratio = (wind_speed_kmh / wind_resistance_kmh.max(1.0)).max(0.0);
    let penalty = 1.0 + 0.20 * ratio.powf(1.2);
    penalty.clamp(1.0, 1.8)
}

fn forward_drag_power_w(
    air_density_kg_m3: f64,
    drag_coefficient: f64,
    frontal_area_m2: f64,
    forward_speed_kmh: f64,
) -> f64 {
    if forward_speed_kmh <= 0.0 {
        return 0.0;
    }

    let speed_m_s = forward_speed_kmh / 3.6;
    0.5 * air_density_kg_m3 * drag_coefficient * frontal_area_m2 * speed_m_s.powi(3)
}

fn profile_power_w(induced_power_w: f64, profile_power_factor: f64) -> f64 {
    (induced_power_w * profile_power_factor).max(0.0)
}

pub fn evaluate_hover(input: &DroneDesignInput) -> Result<DronePhysicsResult, PhysicsError> {
    if input.num_rotors == 0 {
        return Err(PhysicsError::InvalidParameter("num_rotors"));
    }
    if input.prop_diameter_inch <= 0.0 {
        return Err(PhysicsError::InvalidParameter("prop_diameter_inch"));
    }
    if input.battery_wh <= 0.0 {
        return Err(PhysicsError::InvalidParameter("battery_wh"));
    }
    if input.system_efficiency <= 0.0 || input.system_efficiency > 1.0 {
        return Err(PhysicsError::InvalidParameter("system_efficiency"));
    }
    if input.battery_energy_density_wh_kg <= 0.0 {
        return Err(PhysicsError::InvalidParameter(
            "battery_energy_density_wh_kg",
        ));
    }
    if input.usable_battery_fraction <= 0.0 || input.usable_battery_fraction > 1.0 {
        return Err(PhysicsError::InvalidParameter("usable_battery_fraction"));
    }
    if input.environment.air_density_kg_m3 <= 0.0 {
        return Err(PhysicsError::InvalidParameter(
            "environment.air_density_kg_m3",
        ));
    }
    if input.forward_speed_kmh < 0.0 {
        return Err(PhysicsError::InvalidParameter("forward_speed_kmh"));
    }
    if input.drag_coefficient <= 0.0 {
        return Err(PhysicsError::InvalidParameter("drag_coefficient"));
    }
    if input.frontal_area_m2 <= 0.0 {
        return Err(PhysicsError::InvalidParameter("frontal_area_m2"));
    }
    if input.profile_power_factor < 0.0 {
        return Err(PhysicsError::InvalidParameter("profile_power_factor"));
    }

    let prop_radius_m = (input.prop_diameter_inch * 0.0254) / 2.0;
    let disk_area_m2 = input.num_rotors as f64 * std::f64::consts::PI * prop_radius_m.powi(2);

    let battery_mass_kg = input.battery_wh / input.battery_energy_density_wh_kg;
    let total_mass_kg = input.frame_mass_kg + input.payload_mass_kg + battery_mass_kg;
    let thrust_required_n = total_mass_kg * GRAVITY;

    let ideal_induced_w = induced_power_w(
        thrust_required_n,
        input.environment.air_density_kg_m3,
        disk_area_m2,
    );

    let induced_real_w = ideal_induced_w / input.system_efficiency;
    let wind_multiplier =
        wind_power_multiplier(input.environment.wind_speed_kmh, input.wind_resistance_kmh);
    let hover_wind_corrected_w = induced_real_w * wind_multiplier;

    // Advanced extension for forward flight:
    // - translational aerodynamic drag term (v^3 scaling),
    // - rotor profile/parasitic contribution from induced baseline.
    let drag_power_w = forward_drag_power_w(
        input.environment.air_density_kg_m3,
        input.drag_coefficient,
        input.frontal_area_m2,
        input.forward_speed_kmh,
    );
    let profile_w = profile_power_w(hover_wind_corrected_w, input.profile_power_factor);
    let corrected_power_w = hover_wind_corrected_w + drag_power_w + profile_w;

    let usable_energy_wh = input.battery_wh * input.usable_battery_fraction;
    let flight_time_min = (usable_energy_wh * 60.0) / corrected_power_w;

    let feasible = flight_time_min > 0.0
        && flight_time_min >= input.target_autonomy_min
        && input.environment.wind_speed_kmh <= input.wind_resistance_kmh * 1.25;

    let reason = if feasible {
        "OK"
    } else if input.environment.wind_speed_kmh > input.wind_resistance_kmh * 1.25 {
        "wind exceeds resistance envelope"
    } else {
        "autonomy below target"
    }
    .to_string();

    Ok(DronePhysicsResult {
        feasible,
        flight_time_min,
        total_mass_kg,
        power_required_w: corrected_power_w,
        thrust_required_n,
        disk_area_m2,
        reason,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use approx::assert_relative_eq;

    #[test]
    fn test_hover_equations_are_reasonable() {
        let input = DroneDesignInput::default();
        let result = evaluate_hover(&input).expect("valid physics");
        assert!(result.total_mass_kg > 0.0);
        assert!(result.power_required_w > 0.0);
        assert!(result.disk_area_m2 > 0.0);
        assert_relative_eq!(
            result.thrust_required_n,
            result.total_mass_kg * GRAVITY,
            epsilon = 1e-8
        );
    }

    #[test]
    fn test_invalid_parameters_fail() {
        let mut input = DroneDesignInput::default();
        input.num_rotors = 0;
        let err = evaluate_hover(&input).expect_err("must fail");
        assert_eq!(err.to_string(), "invalid parameter: num_rotors");
    }

    #[test]
    fn test_wind_penalizes_autonomy() {
        let calm = DroneDesignInput::default();
        let mut windy = DroneDesignInput::default();
        windy.environment.wind_speed_kmh = 50.0;

        let calm_result = evaluate_hover(&calm).expect("calm valid");
        let windy_result = evaluate_hover(&windy).expect("windy valid");

        assert!(windy_result.power_required_w > calm_result.power_required_w);
        assert!(windy_result.flight_time_min < calm_result.flight_time_min);
    }
    #[test]
    fn test_forward_flight_drag_penalizes_autonomy() {
        let hover = DroneDesignInput::default();
        let mut forward = DroneDesignInput::default();
        forward.forward_speed_kmh = 45.0;

        let hover_result = evaluate_hover(&hover).expect("hover valid");
        let forward_result = evaluate_hover(&forward).expect("forward valid");

        assert!(forward_result.power_required_w > hover_result.power_required_w);
        assert!(forward_result.flight_time_min < hover_result.flight_time_min);
    }

    #[test]
    fn test_invalid_advanced_inputs_fail() {
        let mut input = DroneDesignInput::default();
        input.frontal_area_m2 = 0.0;

        let err = evaluate_hover(&input).expect_err("must fail");
        assert_eq!(err.to_string(), "invalid parameter: frontal_area_m2");
    }
}
