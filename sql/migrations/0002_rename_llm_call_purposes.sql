-- One purpose per LLM step (docs/naming.md, section "Purpose").
ALTER TABLE llm_calls DROP CONSTRAINT llm_calls_purpose_check;

-- Old 'answer' rows mixed chat replies with hotel and ticket cards and cannot be told apart;
-- they all become normal_answer
UPDATE llm_calls SET purpose = CASE purpose
    WHEN 'classify' THEN 'orchestrate'
    WHEN 'discover' THEN 'trip_draft'
    WHEN 'suggest' THEN 'suggest_destinations'
    WHEN 'generate' THEN 'generate_plan'
    WHEN 'edit' THEN 'edit_plan'
    WHEN 'answer' THEN 'normal_answer'
    ELSE purpose
END;

-- guard: the chat guardrail's topic check; embed: the guardrail's embedding guard
ALTER TABLE llm_calls ADD CONSTRAINT llm_calls_purpose_check CHECK (purpose IN (
    'orchestrate', 'guard', 'trip_draft', 'suggest_destinations', 'normal_answer', 'advice',
    'hotel_options', 'flight_options', 'generate_plan', 'edit_plan', 'repair', 'embed'
));
