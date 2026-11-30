"""Preview live news safely: no email and no delivery-history changes."""
from digest.main import run_once


if __name__ == '__main__':
    run_once(max_items_per_topic=1, dry_run=True)
