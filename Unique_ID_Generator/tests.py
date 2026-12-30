import pytest
from snowflakeGenerator import SnowFlakeGenerator, ClockMovedBackwardError, CUSTOM_EPOCH
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

def fake_clock(*offsets):
    values = iter(CUSTOM_EPOCH + t for t in offsets)
    return lambda: next(values)


def test_clock_moves_backwards():
    # Tests whether the clock is out of sync
    generator = SnowFlakeGenerator(1, 1, fake_clock(105, 100))
    with pytest.raises(ClockMovedBackwardError):
        generator.next_id()

def test_out_of_range_values():
    with pytest.raises(ValueError):
        generator1 = SnowFlakeGenerator(100, 1) # datacenter id out of range
        generator2 = SnowFlakeGenerator(1, 123) # machine id out of range
        
        # out of range timestamp
        generator3 = SnowFlakeGenerator(1, 1, fake_clock(100, datetime(3000, 1, 1).timestamp() * 1000))
        generator3.next_id()

def test_id_overflow_per_millisecond():
    # tests overflow of ids per millisecond
    generator = SnowFlakeGenerator(1, 1, fake_clock(*[100] * 4097, 101))
    ids = [generator.next_id() for _ in range(4097)]
    millisecond_100 = generator.decompose(ids[-3]) # 4095
    millisecond_100_overflow = generator.decompose(ids[-2]) # 4096 [seq num resets to 0] - full for 1 millisecond - waits for next millisecond
    millisecond_101 = generator.decompose(ids[-1]) # 1

    assert (millisecond_100.timestamp, millisecond_100.sequence_number) == (100, 4095)
    assert (millisecond_100_overflow.timestamp, millisecond_100_overflow.sequence_number) == (101, 0)
    assert (millisecond_101.timestamp, millisecond_101.sequence_number) == (101, 1)
    assert len(set(ids)) == 4097

def test_unique_across_threads():
    # Tests unique ids across threads
    generator = SnowFlakeGenerator(1, 1)

    with ThreadPoolExecutor(max_workers=8) as executor:
        ids = list(executor.map(lambda _: generator.next_id(), range(10000)))

    assert len(set(ids)) == len(ids)