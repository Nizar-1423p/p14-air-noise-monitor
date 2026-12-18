#pragma once
#include <stddef.h>
#include <stdint.h>
#include "a_weighting.h"

struct SensorData {
  float temp_c;
  bool temp_ok;
  float humidity_pct;
  bool hum_ok;
  int gas_mv;
  bool warmed_up;
  float noise_raw_db;
  bool audio_ok;
};

// Non-fatal init: returns false if I2S fails; caller MUST NOT halt the MCU.
bool sensors_init();
void sensors_poll_audio();
SensorData sensors_finalize_and_read();
void sensors_reset_audio_window();

// Pure C++11 DSP helpers (no global static filter state).
bool audio_accumulate_chunk(
    const int32_t* raw_i2s_samples,
    size_t count,
    AWeightFilter* a_filter,
    double* io_sq_sum,
    uint64_t* io_sample_count);

bool audio_finalize_db(
    double sq_sum,
    uint64_t sample_count,
    float* out_raw_db);
