from datetime import datetime, timezone
import time
from collections import namedtuple

# Twitter snowflake approach

# Sign bit (1) | Timestamp (41) | Datacenter ID (5) | Machine ID (5) | Sequence number (12)

# constants for shifts
#     | 0 | timestamp | datacenter | machine | sequence |
#       1      41           5           5         12
#                     ↑           ↑          ↑          ↑
#                     bit 22      bit 17     bit 12     bit 0    ← where each slot starts
MACHINE_SHIFT = 12
DATACENTER_SHIFT = 17
TIMESTAMP_SHIFT= 22
# SIGN = 63 - as the first bit is always 0 it doesn't matter to OR the sign

# The custom ids for datacenter and machine
DATACENTER_ID = 30
MACHINE_ID = 12
SEQ_NUMBER = 1324

CUSTOM_EPOCH = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)

# Bits
SEQ_NUMBER_BITS = 12
MACHINE_ID_BITS = 5
DATACENTER_ID_BITS = 5
TIMESTAMP_BITS = 41
SIGN_BIT = 1

decompose_unique_id = namedtuple("SnowflakeID", [
    "timestamp", "datacenter_id", "machine_id", "sequence_number"
])

def check_max(number, bits):
    return 0 <= number <= ((1 << bits) - 1)

def current_millis():
    return int(time.time_ns() // 1e6)

def compose(timestamp, datacenter_id, machine_id, sequence_number):
    if not check_max(timestamp, TIMESTAMP_BITS):
        raise ValueError(f"Time stamp bits must be >= 0 and <= {(1 << TIMESTAMP_BITS) - 1}")
    if not check_max(datacenter_id, DATACENTER_ID_BITS):
        raise ValueError(f"Data center ID bits must be >= 0 and <= {(1 << DATACENTER_ID_BITS) - 1}")
    if not check_max(machine_id, MACHINE_ID_BITS):
        raise ValueError(f"Machine ID bits must be >= 0 and <= {(1 << MACHINE_ID_BITS) - 1}")
    if not check_max(sequence_number, SEQ_NUMBER_BITS):
        raise ValueError(f"Sequence number must be >= 0 and <= {(1 << SEQ_NUMBER_BITS) - 1}")

    print(timestamp, datacenter_id, machine_id, sequence_number)

    machine_id_shifted = machine_id << MACHINE_SHIFT
    datacenter_id_shifted = datacenter_id << DATACENTER_SHIFT
    timestamp_shifted = timestamp << TIMESTAMP_SHIFT

    print(timestamp_shifted, machine_id_shifted, datacenter_id_shifted, sequence_number)
    return timestamp_shifted | datacenter_id_shifted | machine_id_shifted | sequence_number 


def decompose(snowflake_id):

    seq_num = snowflake_id & (1 << SEQ_NUMBER_BITS) - 1
    machine_id = snowflake_id >> SEQ_NUMBER_BITS & (1 << MACHINE_ID_BITS) - 1
    datacenter_id = snowflake_id >> (SEQ_NUMBER_BITS + MACHINE_ID_BITS) & (1 << DATACENTER_ID_BITS) - 1
    timestamp = snowflake_id >> (SEQ_NUMBER_BITS + MACHINE_ID_BITS + DATACENTER_ID_BITS) & (1 << TIMESTAMP_BITS) - 1

    id = decompose_unique_id(
        timestamp=timestamp,
        datacenter_id=datacenter_id,
        machine_id=machine_id,
        sequence_number=seq_num
    )

    return id

if __name__ == "__main__":

    res = compose(current_millis() - CUSTOM_EPOCH, DATACENTER_ID, MACHINE_ID, SEQ_NUMBER)

    print(res, bin(res), len(bin(res)))

    res2 = decompose(res)
    print(res2) 