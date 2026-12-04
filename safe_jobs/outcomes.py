"""The rule every job here shares: a fact and the inability to measure it are not the same answer.

  CONFIRMED = 0  the run did what it was asked, or refused for a reason it can name
  NO_MATCH  = 2  it looked, and there was nothing to act on (or the limit said no)
  NOT_READ  = 3  it could not look, so nothing is claimed about what it could not see

A scheduled job that returns the same code for those two facts teaches its operator to stop reading the
log. That is the defect this repo is about, and every other rule here exists to keep the codes honest.
"""

CONFIRMED, NO_MATCH, NOT_READ = 0, 2, 3

CODE_NAME = {CONFIRMED: "CONFIRMED", NO_MATCH: "NO MATCH", NOT_READ: "NOT READ"}


def describe(code, looked_for, showed):
    name = CODE_NAME.get(code, "UNKNOWN CODE")
    return name + " — looked for " + str(looked_for) + "; the data showed: " + str(showed)


def worst(states):
    """The weakest fact the run produced. A run that could not look cannot be reported as clean."""
    if NOT_READ in states:
        return NOT_READ
    if NO_MATCH in states:
        return NO_MATCH
    return CONFIRMED
