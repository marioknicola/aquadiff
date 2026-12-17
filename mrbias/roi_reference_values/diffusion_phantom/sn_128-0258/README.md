# CaliberMRI diffusion phantom 128-0258 (GSTT)

Source: CaliberMRI "Reference measurements for model 128: Diffusion phantom with serial
number 128-0258" (Excel, received 17 December 2026), which cites NIST Report of
Measurement CaliberMRI_PVP_20221201 (Report D5, August 2023).

- `DW_3T_CaliberMRI_certificate_128-0258.csv`: ADC at 3.0 T for water and 10-50% PVP,
  0-37 °C in 1 °C steps (duplicate vial rows removed). Uncertainty is one standard deviation.
  CaliberMRI derived these from a quadratic fit to the NIST values; between whole degrees
  AQUADIFF interpolates linearly, as CaliberMRI does.
- `LC_thermometer_transitions_128-0258.csv`: measured transition temperatures of the
  10 liquid-crystal thermometer cells (nominal 15-24 °C). For automatic temperature reading.

The certificate gives 3.0 T values only.
