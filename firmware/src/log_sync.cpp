#include "log_sync.h"

#include <Arduino.h>
#include <string.h>

#include "log_format.h"
#include "log_store.h"
#include "messages.h"
#include "mqtt_link.h"
#include "remote_log.h"
#include "time_sync.h"

namespace log_sync {

namespace {

constexpr int WINDOW = contract::LOG_CHUNK_WINDOW;
constexpr unsigned long RESEND_AFTER_MS = contract::LOG_CHUNK_RESEND_AFTER_S * 1000UL;

struct Flight {
    log_store::Ref ref;
    unsigned long sentAt;
    bool used;
};

Flight flight[WINDOW] = {};
log_store::Ref cursor;  // the last chunk sent; the next one comes after it
bool haveCursor = false;
bool wasReady = false;
uint32_t sentSinceIdle = 0;
char payload[contract::LOG_CHUNK_PAYLOAD_SIZE];

bool same(const log_store::Ref& ref, const char* sessionId, uint32_t seq) {
    return ref.seq == seq && strcmp(ref.sessionId, sessionId) == 0;
}

int inFlight() {
    int count = 0;
    for (const Flight& f : flight) count += f.used ? 1 : 0;
    return count;
}

Flight* findFlight(const char* sessionId, uint32_t seq) {
    for (Flight& f : flight) {
        if (f.used && same(f.ref, sessionId, seq)) return &f;
    }
    return nullptr;
}

void reset() {
    for (Flight& f : flight) f.used = false;
    haveCursor = false;
}

void handleAcks() {
    contract::LogChunkAck ack;
    while (mqtt_link::popLogChunkAck(ack)) {
        bool known = log_store::acknowledge(ack.sessionId, ack.seq);
        Flight* f = findFlight(ack.sessionId, ack.seq);
        if (f) f->used = false;
        LOGC_DEBUG(contract::COMPONENT_STORAGE, "Log: stuk %s/%lu bevestigd%s", ack.sessionId,
                   static_cast<unsigned long>(ack.seq), known ? "" : " (was al bevestigd)");
    }
}

/** Publishes a stored chunk; false when it was not sent (an unreadable chunk is skipped for good). */
bool send(const log_store::Ref& ref) {
    contract::LogChunk chunk;
    uint32_t bootEpoch = 0;
    if (!log_store::read(ref, chunk, bootEpoch)) {
        LOG_WARN("Log: stuk %s/%lu onleesbaar, overgeslagen", ref.sessionId, static_cast<unsigned long>(ref.seq));
        log_store::acknowledge(ref.sessionId, ref.seq);
        return false;
    }
    size_t length = log_format::serialize(chunk, bootEpoch, payload, sizeof(payload));
    if (length == 0) {
        LOG_WARN("Log: stuk %s/%lu past niet in het contract, overgeslagen", ref.sessionId,
                 static_cast<unsigned long>(ref.seq));
        log_store::acknowledge(ref.sessionId, ref.seq);
        return false;
    }
    if (!mqtt_link::publish(contract::KIND_LOG_CHUNK, payload, 1, false)) {
        return false;
    }
    LOGC_DEBUG(contract::COMPONENT_STORAGE, "Log: stuk %s/%lu verstuurd (%u s%s)", ref.sessionId,
               static_cast<unsigned long>(ref.seq), chunk.seconds, bootEpoch ? "" : ", zonder kloktijd");
    sentSinceIdle++;
    return true;
}

}  // namespace

void maintain() {
    handleAcks();
    bool ready = mqtt_link::connected() && time_sync::synced();
    if (!ready) {
        if (wasReady) reset();  // after the reconnect: again from the oldest unacknowledged chunk
        wasReady = false;
        return;
    }
    if (!wasReady) {
        wasReady = true;
        reset();
        uint32_t waiting = log_store::pending();
        if (waiting > 0) {
            LOG_INFO("Log: %lu stukken versturen", static_cast<unsigned long>(waiting));
        }
    }

    unsigned long now = millis();
    for (Flight& f : flight) {
        if (f.used && now - f.sentAt >= RESEND_AFTER_MS) {
            LOGC_DEBUG(contract::COMPONENT_STORAGE, "Log: geen bevestiging voor %s/%lu, opnieuw", f.ref.sessionId,
                       static_cast<unsigned long>(f.ref.seq));
            if (send(f.ref)) {
                f.sentAt = now;
            } else {
                f.used = false;
            }
            return;  // one publish per call
        }
    }

    if (inFlight() >= WINDOW) {
        return;
    }
    log_store::Ref next;
    if (!log_store::next(haveCursor ? &cursor : nullptr, next)) {
        if (inFlight() == 0 && sentSinceIdle > 0 && log_store::pending() == 0) {
            LOG_INFO("Log: alles bevestigd (%lu stukken verstuurd)", static_cast<unsigned long>(sentSinceIdle));
            sentSinceIdle = 0;
        }
        if (inFlight() == 0) haveCursor = false;  // start at the oldest again (e.g. a chunk that was skipped)
        return;
    }
    cursor = next;
    haveCursor = true;
    if (findFlight(next.sessionId, next.seq)) {
        return;  // already on its way; the next call looks further
    }
    for (Flight& f : flight) {
        if (!f.used) {
            if (send(next)) {
                f.ref = next;
                f.sentAt = now;
                f.used = true;
            }
            return;
        }
    }
}

}  // namespace log_sync
