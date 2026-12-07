"""Backwards-compatible facade forwarding to story_generator.py."""

from story_generator import (  # noqa: F401
    BASE_DIR,
    CURATED_STORIES,
    EPISODES_DIR,
    HISTORY_PATH,
    IST,
    VALID_EXPRS,
    VALID_ENVIRONMENTS,
    WORK_DIR,
    commit_episode_to_history,
    generate_episode,
    load_history,
    main,
)

VALID_SETS = VALID_ENVIRONMENTS

if __name__ == "__main__":
    main()
