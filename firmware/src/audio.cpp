#include "audio.h"

#include <Arduino.h>
#include <driver/i2s.h>
#include <math.h>

#include "components.h"
#include "pins.h"
#include "remote_log.h"

namespace audio {

namespace {

using components::Id;
using components::State;

constexpr i2s_port_t MIC_PORT = I2S_NUM_0;
constexpr i2s_port_t SPEAKER_PORT = I2S_NUM_1;
constexpr int MIC_RATE = 16000;
constexpr int SPEAKER_RATE = 16000;
constexpr float TONE_HZ = 660.0f;
constexpr int16_t TONE_AMPLITUDE = 2000;  // ~-24 dBFS: soft (the amplifier runs on the battery voltage)
constexpr int MAX_TONE_S = 3;             // hard limit, also when a command asks for more

bool micOk = false, speakerOk = false;
float micDb = NAN;
// Sound level over one window (~1 s)
double sum = 0, sumSquares = 0;
uint32_t samples = 0;
int16_t minSample = INT16_MAX, maxSample = INT16_MIN;
int silentWindows = 0;

unsigned long toneUntil = 0;
float phase = 0;

bool startMic() {
    i2s_config_t config = {};
    config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX | I2S_MODE_PDM);
    config.sample_rate = MIC_RATE;
    config.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
    config.channel_format = I2S_CHANNEL_FMT_ONLY_LEFT;
    config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    config.dma_buf_count = 4;
    config.dma_buf_len = 256;
    if (i2s_driver_install(MIC_PORT, &config, 0, nullptr) != ESP_OK) {
        return false;
    }
    i2s_pin_config_t pinConfig = {};
    pinConfig.mck_io_num = I2S_PIN_NO_CHANGE;
    pinConfig.bck_io_num = I2S_PIN_NO_CHANGE;
    pinConfig.ws_io_num = pins::PDM_CLK;
    pinConfig.data_out_num = I2S_PIN_NO_CHANGE;
    pinConfig.data_in_num = pins::PDM_DATA;
    if (i2s_set_pin(MIC_PORT, &pinConfig) != ESP_OK) {
        i2s_driver_uninstall(MIC_PORT);
        return false;
    }
    return true;
}

bool startSpeaker() {
    i2s_config_t config = {};
    config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_TX);
    config.sample_rate = SPEAKER_RATE;
    config.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
    config.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
    config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    config.dma_buf_count = 4;
    config.dma_buf_len = 256;
    config.tx_desc_auto_clear = true;  // zeros (silence) when no new samples come
    if (i2s_driver_install(SPEAKER_PORT, &config, 0, nullptr) != ESP_OK) {
        return false;
    }
    i2s_pin_config_t pinConfig = {};
    pinConfig.mck_io_num = I2S_PIN_NO_CHANGE;
    pinConfig.bck_io_num = pins::I2S_BCLK;
    pinConfig.ws_io_num = pins::I2S_LRC;
    pinConfig.data_out_num = pins::I2S_DOUT;
    pinConfig.data_in_num = I2S_PIN_NO_CHANGE;
    if (i2s_set_pin(SPEAKER_PORT, &pinConfig) != ESP_OK) {
        i2s_driver_uninstall(SPEAKER_PORT);
        return false;
    }
    i2s_zero_dma_buffer(SPEAKER_PORT);
    return true;
}

void finishMicWindow() {
    if (samples == 0) return;
    double mean = sum / samples;
    double variance = sumSquares / samples - mean * mean;
    double rms = sqrt(variance > 0 ? variance : 0);
    micDb = rms > 0 ? static_cast<float>(20.0 * log10(rms / 32768.0)) : -120.0f;
    if (maxSample == minSample) {
        // A real microphone always has some noise. Allow a few windows (start-up) before saying so.
        if (++silentWindows >= 3) {
            micDb = NAN;
            components::set(Id::Microphone, State::Error, "geen signaal (CLK en DATA omgewisseld?)");
        }
    } else {
        silentWindows = 0;
        components::set(Id::Microphone, State::Ok, "SPM1423");
    }
    sum = sumSquares = 0;
    samples = 0;
    minSample = INT16_MAX;
    maxSample = INT16_MIN;
}

void readMic() {
    int16_t buf[256];
    size_t bytes = 0;
    // Timeout 0: take only what is already there
    while (i2s_read(MIC_PORT, buf, sizeof(buf), &bytes, 0) == ESP_OK && bytes > 0) {
        size_t n = bytes / sizeof(int16_t);
        for (size_t i = 0; i < n; i++) {
            int16_t s = buf[i];
            sum += s;
            sumSquares += static_cast<double>(s) * s;
            if (s < minSample) minSample = s;
            if (s > maxSample) maxSample = s;
        }
        samples += n;
        if (samples >= static_cast<uint32_t>(MIC_RATE)) {
            finishMicWindow();
        }
    }
}

void writeTone() {
    int16_t buf[128 * 2];  // stereo frames: the MAX98357 plays (L+R)/2
    const float step = 2.0f * static_cast<float>(M_PI) * TONE_HZ / SPEAKER_RATE;
    for (;;) {
        for (size_t i = 0; i < 128; i++) {
            int16_t v = static_cast<int16_t>(TONE_AMPLITUDE * sinf(phase));
            buf[2 * i] = v;
            buf[2 * i + 1] = v;
            phase += step;
            if (phase > 2.0f * static_cast<float>(M_PI)) phase -= 2.0f * static_cast<float>(M_PI);
        }
        size_t written = 0;
        i2s_write(SPEAKER_PORT, buf, sizeof(buf), &written, 0);
        if (written < sizeof(buf)) {
            break;  // DMA buffers full: continue in the next loop (the phase jump of a partial block is inaudible)
        }
    }
}

}  // namespace

void begin() {
    micOk = startMic();
    if (!micOk) {
        components::set(Id::Microphone, State::Error, "I2S0 (PDM) start niet");
    }
    speakerOk = startSpeaker();
    components::set(Id::Speaker, speakerOk ? State::Unchecked : State::Error,
                    speakerOk ? "test met test_speaker" : "I2S1 start niet");
}

void maintain() {
    if (micOk) {
        readMic();
    }
    if (toneUntil != 0) {
        if (static_cast<long>(millis() - toneUntil) >= 0) {
            toneUntil = 0;
            i2s_zero_dma_buffer(SPEAKER_PORT);
            LOG_INFO("Testtoon klaar");
        } else {
            writeTone();
        }
    }
}

bool playTestTone(int seconds) {
    if (!speakerOk) {
        return false;
    }
    if (seconds < 1) seconds = 1;
    if (seconds > MAX_TONE_S) seconds = MAX_TONE_S;
    phase = 0;
    toneUntil = millis() + static_cast<unsigned long>(seconds) * 1000UL;
    if (toneUntil == 0) toneUntil = 1;
    LOG_INFO("Testtoon %d s", seconds);
    writeTone();
    return true;
}

size_t measurements(contract::Measurement* out, size_t max) {
    size_t n = 0;
    if (n < max) out[n++] = {contract::MEASURE_MIC_DB, micDb};
    return n;
}

}  // namespace audio
