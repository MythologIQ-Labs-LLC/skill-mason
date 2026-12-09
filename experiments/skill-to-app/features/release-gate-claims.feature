Feature: Skill-to-app experimental release-gate claims reduction
  The kernel is a conditional function, not a trusted release oracle.
  Its inputs are inert typed observations, not evidence certificates.

  Scenario: All declared gate observations report passed
    Given a nonempty declared owner-target gate matrix and one revision-matched PASS claim per gate
    When the experimental reducer evaluates the untrusted claims
    Then the receipt says CONDITIONAL_ALL_REPORTED_PASS
    And release authority, production eligibility and compilation authority remain false

  Scenario: A required gate is missing
    Given a required target gate without an observation
    When the reducer evaluates the claims
    Then the receipt says EVIDENCE_INCOMPLETE
    And the missing gate is NOT_ESTABLISHED

  Scenario: An observed failure shares a report with missing checks
    Given a claimed failure for the exact candidate revision
    And another required gate with no current observation
    When the reducer evaluates the claims
    Then the receipt says CONDITIONAL_HOLD
    And unresolved gates remain visible

  Scenario: A passing result belongs to another revision
    Given a passing observation tied to a different commit
    When the reducer evaluates the claims
    Then the gate is NOT_ESTABLISHED
    And a claimed green from another revision cannot establish readiness

  Scenario: Two attempts contradict
    Given two observations for the same target and gate
    When the reducer evaluates the claims without an accepted attempt-selection rule
    Then that gate remains NOT_ESTABLISHED

  Scenario: A release policy omits a target
    Given a declared platform without any required gate
    When the reducer evaluates the claims
    Then it refuses TARGET_GAP instead of treating the platform as passed

  Scenario: The user claims an independent approval
    Given unrecognized fields asserting a trusted signature or independent approval
    When the reducer evaluates the claims
    Then it refuses the input without elevating authority
