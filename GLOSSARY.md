# Glossary

Quoted definitions are the operator's own. The rest are working definitions, marked (proposed) until the operator settles them.

|Term|Definition|
|---|---|
|**autodriver**|"the factory that harnesses run under. It supplies their context, rules and Gates, and records what every run did, so an approved spec becomes verified work with as little human help as possible."|
|**Hub**|"el repo de autodriver"|
|**Root Session**|"An autocompressing conversation with an LLM that dispatches and monitors goal loops."|
|**Goal Loop**|"An harness goal loop + Matt Pocock's to-spec skill output + goal prompt."|
|**Brief**|"The message a Root Session writes to start a Goal Loop: the goal, the done bar, where, the constraints and glossary terms, and how to verify."|
|**Base Context**|"Any text that we know it's always in the context window of an agent."|
|**Loop Start Point**|The approved spec. The human's input ends here.|
|**Sprint**|"A work session that ingests, at most, 200k tokens."|
|**Turn**|"Everything what happens between an user's message and an LLM definitive response"|
|**Gate**|A one-way door: merging a pull request, migrating a production database. Deterministic checks run first; the result is reported in full and waits for the operator's yes.|
|**Interval**|A stretch of conversation that follows a fixed protocol, such as a grilling session in rounds or a review against criteria. Compaction keeps it as one unit. (proposed)|
