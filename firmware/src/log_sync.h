#pragma once

// Sends the stored log (log_store) to the backend on `log_chunk` (QoS 1) and handles `log_chunk_ack`.
// Only with a broker connection and once NTP set the clock (time_sync): every chunk then carries boot_epoch
// (null for an old session that never had clock time). At most LOG_CHUNK_WINDOW (4) chunks go out unacknowledged;
// a chunk without ack is sent again after LOG_CHUNK_RESEND_AFTER_S (30 s). After a reconnect it starts again at the
// oldest unacknowledged chunk; the backend stores a duplicate once and acknowledges it again.
// One publish per maintain() call, so the main loop never waits for a backlog.
namespace log_sync {

void maintain();

}  // namespace log_sync
