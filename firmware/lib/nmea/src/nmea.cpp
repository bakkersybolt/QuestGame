#include "nmea.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace nmea {

namespace {

constexpr int MAX_FIELDS = 24;

struct Rule {
    const char* type;
    int blank[10];  // field numbers to empty (1 = first field after the type), ended by 0
};

// Field numbers after "$xxTYPE," (see nmea.h for what stays)
const Rule RULES[] = {
    {"GGA", {2, 3, 4, 5, 9, 10, 11, 12, 0}},
    {"RMC", {3, 4, 5, 6, 7, 8, 10, 11, 0}},
    {"GLL", {1, 2, 3, 4, 0}},
    {"GSA", {0}},
    {"GSV", {0}},
    {"TXT", {0}},
    {"ZDA", {0}},
};

const Rule* ruleFor(const char* type) {
    for (const Rule& rule : RULES) {
        if (strncmp(type, rule.type, 3) == 0) return &rule;
    }
    return nullptr;
}

bool blanked(const Rule& rule, int field) {
    for (int i = 0; i < 10 && rule.blank[i]; i++) {
        if (rule.blank[i] == field) return true;
    }
    return false;
}

/** Splits a sentence body (no $, no checksum) on commas into `fields`; returns the count. */
int fieldsOf(char* body, char** fields) {
    int n = 0;
    fields[n++] = body;
    for (char* p = body; *p && n < MAX_FIELDS; p++) {
        if (*p == ',') {
            *p = '\0';
            fields[n++] = p + 1;
        }
    }
    return n;
}

/** Copies the body of a sentence ("GPGGA,..." without $ and *checksum); false when it is no plain NMEA. */
bool bodyOf(const char* sentence, char* body, size_t size) {
    if (sentence[0] != '$') return false;
    size_t i = 0;
    for (const char* p = sentence + 1; *p && *p != '*'; p++) {
        if (*p < 32 || *p > 126 || *p == '$') return false;
        if (i + 1 >= size) return false;
        body[i++] = *p;
    }
    body[i] = '\0';
    return i >= 6 && body[5] == ',';  // talker (2) + type (3) + comma
}

int toInt(const char* field) {
    return field[0] ? atoi(field) : -1;
}

}  // namespace

size_t splitLines(char* buf, size_t len, char** lines, size_t maxLines) {
    size_t count = 0;
    char* start = nullptr;
    buf[len] = '\0';  // the last line needs an end too
    for (size_t i = 0; i <= len; i++) {
        bool end = i == len || buf[i] == '\n' || buf[i] == '\r' || buf[i] == '\0';
        if (end) {
            if (i < len) buf[i] = '\0';
            if (start && count < maxLines) lines[count++] = start;
            start = nullptr;
        } else if (!start) {
            start = buf + i;
        }
    }
    return count;
}

bool sanitize(const char* in, char* out, size_t outSize) {
    char body[MAX_SENTENCE];
    if (!bodyOf(in, body, sizeof(body))) return false;
    const Rule* rule = ruleFor(body + 2);
    if (!rule) return false;

    char* fields[MAX_FIELDS];
    int n = fieldsOf(body, fields);
    char clean[MAX_SENTENCE];
    size_t len = 0;
    for (int f = 0; f < n; f++) {
        const char* value = blanked(*rule, f) ? "" : fields[f];
        int written = snprintf(clean + len, sizeof(clean) - len, f == 0 ? "%s" : ",%s", value);
        if (written < 0 || static_cast<size_t>(written) >= sizeof(clean) - len) return false;
        len += static_cast<size_t>(written);
    }
    unsigned char checksum = 0;
    for (size_t i = 0; i < len; i++) checksum ^= static_cast<unsigned char>(clean[i]);
    int written = snprintf(out, outSize, "$%s*%02X", clean, checksum);
    return written > 0 && static_cast<size_t>(written) < outSize;
}

void addToSummary(const char* sentence, Summary& summary) {
    char body[MAX_SENTENCE];
    if (!bodyOf(sentence, body, sizeof(body))) return;
    char* fields[MAX_FIELDS];
    int n = fieldsOf(body, fields);
    const char* type = fields[0] + 2;

    if (strcmp(type, "GSV") == 0 && n >= 4) {
        // Every system (talker) sends its own GSV group; its first message carries the total in view
        if (toInt(fields[2]) == 1 && toInt(fields[3]) >= 0) {
            summary.satsInView = (summary.satsInView < 0 ? 0 : summary.satsInView) + toInt(fields[3]);
        }
        for (int f = 7; f < n; f += 4) {
            int snr = toInt(fields[f]);
            if (snr > summary.maxSnr) summary.maxSnr = snr;
        }
    } else if (strcmp(type, "GGA") == 0 && n >= 9) {
        summary.fixQuality = toInt(fields[6]);
        if (fields[8][0]) summary.hdop = static_cast<float>(atof(fields[8]));
        if (strlen(fields[1]) >= 6) {
            snprintf(summary.utc, sizeof(summary.utc), "%.2s:%.2s:%.2s", fields[1], fields[1] + 2, fields[1] + 4);
        }
    } else if (strcmp(type, "GSA") == 0 && n >= 3) {
        summary.fixMode = toInt(fields[2]);
    } else if (strcmp(type, "RMC") == 0 && n >= 2 && !summary.utc[0] && strlen(fields[1]) >= 6) {
        snprintf(summary.utc, sizeof(summary.utc), "%.2s:%.2s:%.2s", fields[1], fields[1] + 2, fields[1] + 4);
    }
}

}  // namespace nmea
