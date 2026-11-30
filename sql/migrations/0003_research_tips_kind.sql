-- Trip research gains a search for tips about the destination (safety, customs, scams), which the
-- planner turns into plan.tips
ALTER TABLE research_results DROP CONSTRAINT research_results_kind_check;
ALTER TABLE research_results ADD CONSTRAINT research_results_kind_check CHECK (kind IN (
    'weather', 'accommodation', 'transport', 'local_transport', 'activities', 'food', 'chat', 'tips'
));
