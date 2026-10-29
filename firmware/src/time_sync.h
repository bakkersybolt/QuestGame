#pragma once

// Clock via NTP (pool.ntp.org, time zone Europe/Amsterdam). Starts once wifi is up; lwIP's SNTP client then keeps
// the clock in sync by itself. Without wifi the clock simply counts on from the last sync (or 1970).
namespace time_sync {

/** Call from loop(): starts SNTP after the first wifi connection and logs "Tijd gelijkgezet" once. */
void maintain();
/** True once the clock has been set via NTP. */
bool synced();

}  // namespace time_sync
