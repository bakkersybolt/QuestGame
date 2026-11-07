#pragma once

#include <stddef.h>

// LittleFS on the data partition (label `spiffs` in partitions_16MB.csv), mounted once, read and write, for the
// voice (/phrases/, read only) and the continuous log (/log/, log_store). Never formatted here: a partition that
// does not mount means "no phrases and no log on flash", it is not wiped.
// `pio run -t uploadfs` replaces the whole partition, so also the unsynchronised log: sync first.
namespace flash_fs {

/** Mounts LittleFS (call once, before voice::begin and log_store::begin). */
void begin();
bool mounted();
size_t totalBytes();
/** Walks the file system: call at most about once a minute. */
size_t usedBytes();

}  // namespace flash_fs
