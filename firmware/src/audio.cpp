#include "audio.h"

#include <Arduino.h>
#include <driver/gpio.h>
#include <driver/i2s.h>
#include <soc/gpio_periph.h>
#include <soc/io_mux_reg.h>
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
constexpr int MIC_RATE = 32000;  // PDM clock ~2 MHz: well inside the 1.0-3.25 MHz of the SPM1423
constexpr int SPEAKER_RATE = 16000;
constexpr float TONE_HZ = 660.0f;
constexpr int16_t TONE_AMPLITUDE = 2000;  // ~-24 dBFS: soft (the amplifier runs on the battery voltage)
constexpr int MAX_TONE_S = 3;             // hard limit, also when a command asks for more
constexpr unsigned long BEEP_MS = 150;
constexpr float BEEP_HZ = 880.0f;
// Speaker DMA: 8 x 512 stereo frames = 256 ms at 16 kHz, so the voice keeps playing while loop() is busy
constexpr int SPEAKER_DMA_BUFS = 8;
constexpr int SPEAKER_DMA_LEN = 512;
// The microphone probe blocks ~0.6 s: not while the speaker plays (the voice would stutter)
constexpr unsigned long SPEAKER_QUIET_MS = 1000;

bool micOk = false, speakerOk = false;
bool micSwapped = false;
bool micLost = false;
unsigned long lastMicTry = 0;
constexpr unsigned long MIC_RETRY_MS = 30000;  // a probe takes ~0.4 s, so not more often  // works with CLK and DATA the other way round than pins.h
float micDb = NAN;
// Sound level over one window (~1 s)
double sum = 0, sumSquares = 0;
uint32_t samples = 0;
int16_t minSample = INT16_MAX, maxSample = INT16_MIN;
int silentWindows = 0;

unsigned long toneUntil = 0;
float toneHz = TONE_HZ;
float phase = 0;
unsigned long lastSpeakerWrite = 0;

// Diagnosis (diag message): the active wiring, the last full window and counters of the I2S driver
int micClk = -1, micData = -1;
char micChannel = '-';
double lastMean = NAN;
int16_t lastMin = 0, lastMax = 0;
uint32_t lastSamples = 0;
uint32_t i2sReads = 0, i2sErrors = 0, i2sBytes = 0, probeRuns = 0;
unsigned long lastProbeAt = 0;

bool installMic(int clk, int data, i2s_channel_fmt_t format) {
    i2s_config_t config = {};
    config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_RX | I2S_MODE_PDM);
    config.sample_rate = MIC_RATE;
    config.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
    config.channel_format = format;
    config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    config.dma_buf_count = 8;
    config.dma_buf_len = 256;
    if (i2s_driver_install(MIC_PORT, &config, 0, nullptr) != ESP_OK) {
        return false;
    }
    i2s_pin_config_t pinConfig = {};
    pinConfig.mck_io_num = I2S_PIN_NO_CHANGE;
    pinConfig.bck_io_num = I2S_PIN_NO_CHANGE;
    pinConfig.ws_io_num = clk;
    pinConfig.data_out_num = I2S_PIN_NO_CHANGE;
    pinConfig.data_in_num = data;
    if (i2s_set_pin(MIC_PORT, &pinConfig) != ESP_OK) {
        i2s_driver_uninstall(MIC_PORT);
        return false;
    }
    return true;
}

/** What one channel did during a probe: its range, and whether it moved (a real microphone always has noise). */
struct Channel {
    int16_t min = INT16_MAX;
    int16_t max = INT16_MIN;
    bool moves() const { return max - min > 2; }
    void describe(char* buf, size_t size, char name) const {
        if (min > max) snprintf(buf, size, "%c-", name);
        else if (moves()) snprintf(buf, size, "%c~%d", name, max - min);
        else snprintf(buf, size, "%c=%d", name, min);
    }
};

/** What one probe saw, for the diag message (the components detail only has room for a summary). */
struct Probe {
    bool ran = false;
    int clk = -1;
    int data = -1;
    Channel left, right;
    int clkToggles = 0;
    int dataToggles = 0;
};
Probe probes[2];

/**
 * Listens ~150 ms in stereo with the given pins. The SPM1423 sends on one clock edge (left or right) and the
 * Grove wires are easy to swap, so the caller tries both pin orders and picks the channel that moves.
 * With the pins swapped the microphone gets no clock and keeps its output off: trying is harmless.
 */
/** Counts level changes on a pin over ~2 ms: a running clock or a talking microphone changes thousands of times. */
int countToggles(int pin) {
    int toggles = 0;
    int last = gpio_get_level(static_cast<gpio_num_t>(pin));
    for (int i = 0; i < 4000; i++) {
        int level = gpio_get_level(static_cast<gpio_num_t>(pin));
        if (level != last) toggles++;
        last = level;
    }
    return toggles;
}

bool probeMic(int clk, int data, Channel& left, Channel& right, int& clkToggles, int& dataToggles) {
    if (!installMic(clk, data, I2S_CHANNEL_FMT_RIGHT_LEFT)) {
        return false;
    }
    int16_t buf[512];
    size_t bytes = 0;
    unsigned long start = millis();
    while (millis() - start < 300) {
        if (i2s_read(MIC_PORT, buf, sizeof(buf), &bytes, pdMS_TO_TICKS(50)) != ESP_OK) break;
        // Skip the start: the microphone wakes up after the clock starts, and the PDM filter settles meanwhile
        // (its settling looks like sound and made a dead microphone look alive)
        if (millis() - start < 100) continue;
        for (size_t i = 0; i + 1 < bytes / sizeof(int16_t); i += 2) {
            // Which slot is "left" differs per chip; only the pair matters here
            Channel* ch[2] = {&left, &right};
            for (int c = 0; c < 2; c++) {
                int16_t s = buf[i + c];
                if (s < ch[c]->min) ch[c]->min = s;
                if (s > ch[c]->max) ch[c]->max = s;
            }
        }
    }
    // Read the pins themselves while the clock runs: tells "no clock" apart from "microphone does not answer"
    // Only turn on the input of the pad: gpio_set_direction() would connect the pin to the plain GPIO output and
    // so cut off the I2S clock, which made every probe report "klok 0"
    PIN_INPUT_ENABLE(GPIO_PIN_MUX_REG[clk]);
    clkToggles = countToggles(clk);
    dataToggles = countToggles(data);
    i2s_driver_uninstall(MIC_PORT);
    return true;
}

bool startMic() {
    struct Try {
        int clk;
        int data;
    };
    const Try tries[] = {{pins::PDM_CLK, pins::PDM_DATA}, {pins::PDM_DATA, pins::PDM_CLK}};
    char seen[2][32] = {"", ""};
    probeRuns++;
    lastProbeAt = millis();
    micClk = micData = -1;
    micChannel = '-';
    for (size_t t = 0; t < 2; t++) {
        Channel left, right;
        int clkToggles = 0, dataToggles = 0;
        probes[t] = Probe();
        if (!probeMic(tries[t].clk, tries[t].data, left, right, clkToggles, dataToggles)) {
            components::set(Id::Microphone, State::Error, "I2S0 (PDM) start niet");
            return false;
        }
        probes[t].ran = true;
        probes[t].clk = tries[t].clk;
        probes[t].data = tries[t].data;
        probes[t].left = left;
        probes[t].right = right;
        probes[t].clkToggles = clkToggles;
        probes[t].dataToggles = dataToggles;
        char l[12], r[12];
        left.describe(l, sizeof(l), 'L');
        right.describe(r, sizeof(r), 'R');
        // k = changes on the clock pin, d = on the data pin (over ~2 ms)
        snprintf(seen[t], sizeof(seen[t]), "%d/%d %s k%d d%d", tries[t].clk, tries[t].data,
                 left.min == right.min && left.max == right.max ? l + 1 : l, clkToggles, dataToggles);
        LOGC_INFO(contract::COMPONENT_MICROPHONE, "Microfoon proef CLK %d DATA %d: %s %s, klok %d, data %d wisselingen", tries[t].clk, tries[t].data,
                 l, r, clkToggles, dataToggles);
        if (!left.moves() && !right.moves()) {
            continue;
        }
        // The slot that moved; with both, left
        i2s_channel_fmt_t format = left.moves() ? I2S_CHANNEL_FMT_ONLY_LEFT : I2S_CHANNEL_FMT_ONLY_RIGHT;
        if (!installMic(tries[t].clk, tries[t].data, format)) {
            components::set(Id::Microphone, State::Error, "I2S0 (PDM) start niet");
            return false;
        }
        micSwapped = t == 1;
        micClk = tries[t].clk;
        micData = tries[t].data;
        micChannel = left.moves() ? 'L' : 'R';
        LOGC_INFO(contract::COMPONENT_MICROPHONE, "Microfoon: CLK %d, DATA %d, kanaal %s", tries[t].clk, tries[t].data, left.moves() ? "L" : "R");
        return true;
    }
    // Silent everywhere: show what each try saw (=value: the line stays at that value, e.g. no power or no clock)
    char detail[64];
    snprintf(detail, sizeof(detail), "stil: %s, %s", seen[0], seen[1]);
    components::set(Id::Microphone, State::Error, detail);
    return false;
}

bool startSpeaker() {
    i2s_config_t config = {};
    config.mode = static_cast<i2s_mode_t>(I2S_MODE_MASTER | I2S_MODE_TX);
    config.sample_rate = SPEAKER_RATE;
    config.bits_per_sample = I2S_BITS_PER_SAMPLE_16BIT;
    config.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
    config.communication_format = I2S_COMM_FORMAT_STAND_I2S;
    config.dma_buf_count = SPEAKER_DMA_BUFS;
    config.dma_buf_len = SPEAKER_DMA_LEN;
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
    lastMean = mean;
    lastMin = minSample;
    lastMax = maxSample;
    lastSamples = samples;
    if (maxSample == minSample) {
        // A real microphone always has some noise. Allow a few windows (start-up) before saying so.
        if (++silentWindows >= 3) {
            micDb = NAN;
            micLost = true;  // maintain() stops the driver and probes again
        }
    } else {
        silentWindows = 0;
        components::set(Id::Microphone, State::Ok,
                        micSwapped ? "werkt, maar CLK en DATA zijn omgewisseld (draden of pins.h)" : "SPM1423");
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
    for (;;) {
        esp_err_t result = i2s_read(MIC_PORT, buf, sizeof(buf), &bytes, 0);
        i2sReads++;
        if (result != ESP_OK) {
            i2sErrors++;
            break;
        }
        if (bytes == 0) break;
        i2sBytes += bytes;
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
            if (micLost) return;
        }
    }
}

void writeTone() {
    int16_t buf[128 * 2];  // stereo frames: the MAX98357 plays (L+R)/2
    const float step = 2.0f * static_cast<float>(M_PI) * toneHz / SPEAKER_RATE;
    lastSpeakerWrite = millis();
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

void startTone(float hz, unsigned long ms) {
    toneHz = hz;
    phase = 0;
    toneUntil = millis() + ms;
    if (toneUntil == 0) toneUntil = 1;
    writeTone();
}

}  // namespace

void begin() {
    micOk = startMic();  // sets the state itself when it fails; maintain() tries again every 30 s
    lastMicTry = millis();
    speakerOk = startSpeaker();
    components::set(Id::Speaker, speakerOk ? State::Unchecked : State::Error,
                    speakerOk ? "test met test_speaker" : "I2S1 start niet");
}

void maintain() {
    if (micOk) {
        readMic();
        if (micLost) {
            micLost = false;
            micOk = false;
            silentWindows = 0;
            i2s_driver_uninstall(MIC_PORT);
            components::set(Id::Microphone, State::Error, "viel stil; zoekt opnieuw");
            lastMicTry = millis() - MIC_RETRY_MS + 2000;  // probe again in 2 s
        }
    } else if (millis() - lastMicTry >= MIC_RETRY_MS && !speakerActive()) {
        lastMicTry = millis();
        micOk = startMic();
    }
    if (toneUntil != 0) {
        if (static_cast<long>(millis() - toneUntil) >= 0) {
            toneUntil = 0;
            i2s_zero_dma_buffer(SPEAKER_PORT);
            if (toneHz == TONE_HZ) LOGC_INFO(contract::COMPONENT_SPEAKER, "Testtoon klaar");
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
    startTone(TONE_HZ, static_cast<unsigned long>(seconds) * 1000UL);
    LOGC_INFO(contract::COMPONENT_SPEAKER, "Testtoon %d s", seconds);
    return true;
}

bool speakerReady() {
    return speakerOk;
}

bool beep() {
    if (!speakerOk) {
        return false;
    }
    startTone(BEEP_HZ, BEEP_MS);
    return true;
}

bool toneActive() {
    return toneUntil != 0;
}

bool speakerActive() {
    return toneUntil != 0 || millis() - lastSpeakerWrite < SPEAKER_QUIET_MS;
}

size_t writeSpeaker(const int16_t* frames, size_t count) {
    if (!speakerOk || count == 0) {
        return 0;
    }
    size_t written = 0;
    i2s_write(SPEAKER_PORT, frames, count * 2 * sizeof(int16_t), &written, 0);  // timeout 0: never waits
    lastSpeakerWrite = millis();
    return written / (2 * sizeof(int16_t));
}

size_t measurements(contract::Measurement* out, size_t max) {
    size_t n = 0;
    if (n < max) out[n++] = {contract::MEASURE_MIC_DB, micDb};
    return n;
}

size_t micDiag(contract::DiagField* out, size_t max) {
    // Text for the diag message; valid until the next call (the diag module publishes right away)
    static char channel[2];
    static char probeText[2][80];
    channel[0] = micChannel;
    channel[1] = '\0';
    for (int t = 0; t < 2; t++) {
        const Probe& p = probes[t];
        if (!p.ran) {
            snprintf(probeText[t], sizeof(probeText[t]), "nog niet gedaan");
            continue;
        }
        char l[12], r[12];
        p.left.describe(l, sizeof(l), 'L');
        p.right.describe(r, sizeof(r), 'R');
        snprintf(probeText[t], sizeof(probeText[t]), "CLK %d DATA %d: %s %s, klok %d, data %d wisselingen", p.clk,
                 p.data, l, r, p.clkToggles, p.dataToggles);
    }
    const auto range = [](const Channel& c) { return c.min > c.max ? NAN : static_cast<double>(c.max - c.min); };
    contract::DiagField fields[] = {
        {"running", micOk ? 1.0 : 0.0, nullptr},
        {"clk_pin", micClk < 0 ? NAN : static_cast<double>(micClk), nullptr},
        {"data_pin", micData < 0 ? NAN : static_cast<double>(micData), nullptr},
        {"channel", 0, channel},
        {"swapped", micSwapped ? 1.0 : 0.0, nullptr},
        {"level_dbfs", micDb, nullptr},
        {"mean", lastMean, nullptr},
        {"min", lastSamples ? static_cast<double>(lastMin) : NAN, nullptr},
        {"max", lastSamples ? static_cast<double>(lastMax) : NAN, nullptr},
        {"window_samples", static_cast<double>(lastSamples), nullptr},
        {"silent_windows", static_cast<double>(silentWindows), nullptr},
        {"i2s_reads", static_cast<double>(i2sReads), nullptr},
        {"i2s_errors", static_cast<double>(i2sErrors), nullptr},
        {"i2s_bytes", static_cast<double>(i2sBytes), nullptr},
        {"probes", static_cast<double>(probeRuns), nullptr},
        {"last_probe_s", probeRuns ? (millis() - lastProbeAt) / 1000.0 : NAN, nullptr},
        {"probe_1", 0, probeText[0]},
        {"probe_1_l_range", probes[0].ran ? range(probes[0].left) : NAN, nullptr},
        {"probe_1_r_range", probes[0].ran ? range(probes[0].right) : NAN, nullptr},
        {"probe_1_clk_toggles", probes[0].ran ? probes[0].clkToggles : NAN, nullptr},
        {"probe_1_data_toggles", probes[0].ran ? probes[0].dataToggles : NAN, nullptr},
        {"probe_2", 0, probeText[1]},
        {"probe_2_l_range", probes[1].ran ? range(probes[1].left) : NAN, nullptr},
        {"probe_2_r_range", probes[1].ran ? range(probes[1].right) : NAN, nullptr},
        {"probe_2_clk_toggles", probes[1].ran ? probes[1].clkToggles : NAN, nullptr},
        {"probe_2_data_toggles", probes[1].ran ? probes[1].dataToggles : NAN, nullptr},
    };
    size_t n = 0;
    for (const auto& field : fields) {
        if (n < max) out[n++] = field;
    }
    return n;
}

}  // namespace audio
