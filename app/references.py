from datetime import datetime


# one shared instance so refs don't clash
# db column is UNIQUE as well just in case
class _ReferenceGenerator:
    def __init__(self):
        self._counter = 0

    def next_ref(self):
        self._counter += 1
        # format: EVT-YYYYMMDD-NNNN
        stamp = datetime.now().strftime("%Y%m%d")
        return f"EVT-{stamp}-{self._counter:04d}"


reference_generator = _ReferenceGenerator()
