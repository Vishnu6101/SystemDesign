import time
from datetime import datetime, timezone
from collections import namedtuple
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

def current_millis():
    return int(time.time_ns() // 1e6)

DATACENTER_ID = 17 # random number within 5 bits (<= 31)
MACHINE_ID = 20  # random number within 5 bits (<= 31)
CUSTOM_EPOCH = int(datetime(2026, 12, 1, tzinfo=timezone.utc).timestamp() * 1000)

TIMESTAMP_BITS = 41
DATACENTER_ID_BITS = 5
MACHINE_ID_BITS = 5
SEQUENCE_NUMBER_BITS = 12

TIMESTAMP_SHIFT_BITS = 22
DATACENTER_SHIFT_BITS = 17
MACHINE_SHIFT_BITS = 12

class ClockMovedBackwardError(Exception):
    pass

class SnowFlakeGenerator:
    def __init__(self, datacenter_id, machine_id, clock=current_millis):

        self.datacenter_id = datacenter_id
        self.machine_id = machine_id
        self.clock = clock
        self._last_timestamp = self.clock() - CUSTOM_EPOCH
        self._sequence_number = 0
        self.decompose_unique_id = namedtuple("SnowFlakeID", [
            "timestamp", "timestamp_human_readable", "datacenter_id", "machine_id", "sequence_number"
        ])
        self._next_id_lock = threading.Lock()

        # check max for datacenter and machine ids
        if not self.check_max(self.datacenter_id, DATACENTER_ID_BITS):
            raise ValueError(f"Data center ID bits must be >= 0 and <= {(1 << DATACENTER_ID_BITS) - 1}")
        if not self.check_max(self.machine_id, MACHINE_ID_BITS):
            raise ValueError(f"Machine ID bits must be >= 0 and <= {(1 << MACHINE_ID_BITS) - 1}")

    def check_max(self, number, bits):
        return 0 <= number <= ((1 << bits) - 1)

    def compose(self, timestamp):

        if not self.check_max(timestamp, TIMESTAMP_BITS):
            raise ValueError(f"Time stamp bits must be >= 0 and <= {(1 << TIMESTAMP_BITS) - 1}")

        shifted_timestamp = timestamp << TIMESTAMP_SHIFT_BITS
        shifted_datacenter_id = self.datacenter_id << DATACENTER_SHIFT_BITS
        shifted_machine_id = self.machine_id << MACHINE_SHIFT_BITS

        snowflake_id = shifted_timestamp | shifted_datacenter_id | shifted_machine_id | self._sequence_number
        return snowflake_id

    def wait_for_next_ms(self):
        time.sleep(0.001)
        return self._last_timestamp + 1

    def next_id(self):
        with self._next_id_lock:
            now = self.clock() - CUSTOM_EPOCH
            # print("now", now)

            if now < self._last_timestamp:
                raise ClockMovedBackwardError(f"Clock went back Exception. Clock went back by {self._last_timestamp - now} milli seconds")

            if now == self._last_timestamp:
                self._sequence_number = self._sequence_number + 1
                # masking (4095 + 1) & 4095 -- 0
                self._sequence_number = self._sequence_number & ((1 << SEQUENCE_NUMBER_BITS) - 1)

                if self._sequence_number == 0:
                    # print("Overflowed")
                    now = self.wait_for_next_ms()

            else:
                self._sequence_number = 0

            # print("last timestamp", self._last_timestamp)
            self._last_timestamp = now
            return self.compose(now)

    def decompose(self, snowflake_id):
        sequence_number = snowflake_id & (1 << SEQUENCE_NUMBER_BITS) - 1
        machine_id = snowflake_id >> SEQUENCE_NUMBER_BITS & (1 << MACHINE_ID_BITS) - 1
        datacenter_id = snowflake_id >> (SEQUENCE_NUMBER_BITS + MACHINE_ID_BITS) & (1 << DATACENTER_ID_BITS) - 1
        timestamp = snowflake_id >> (SEQUENCE_NUMBER_BITS + MACHINE_ID_BITS + DATACENTER_ID_BITS) & (1 << TIMESTAMP_BITS) - 1
        timestamp_human_readable = datetime.fromtimestamp((timestamp + CUSTOM_EPOCH) / 1000, tz=timezone.utc)

        decomposed_id = self.decompose_unique_id(
            timestamp=timestamp,
            timestamp_human_readable=timestamp_human_readable,
            datacenter_id=datacenter_id,
            machine_id=machine_id,
            sequence_number=sequence_number
        )

        return decomposed_id


if __name__ == "__main__":
    unique_id_generator = SnowFlakeGenerator(DATACENTER_ID, MACHINE_ID)

    for i in range(30):
        unique_id = unique_id_generator.next_id()
        print(f"Generated unique id {unique_id}")
        decomposed_id = unique_id_generator.decompose(unique_id)
        print(f"Decomposed {unique_id} --> {decomposed_id}")

    # Using Threads
    def generate_id(_):
        unique_id = unique_id_generator.next_id()
        decomposed_id = unique_id_generator.decompose(unique_id)
        return unique_id, decomposed_id
    
    with ThreadPoolExecutor(max_workers=10) as executor:
        for unique_id, decomposed_id in executor.map(generate_id, range(100)):
            print(f"Generated unique ID {unique_id} --> {decomposed_id}")
