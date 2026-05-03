# Couple of utils copied from localhub. Easier to just duplicate.
import math
import time

'''Returns the current unix timestamp (seconds)'''
def unix_now() -> int:
    return int(math.floor(time.time()))

def readable_timestamp() -> str:
    return time.strftime("%Y%m%d-%H%M%S")