-- Demonstrates CAS mesh checkpoints, stale-version conflict rejection, decisions, and memory search.
local initial = mesh_put("checkpoint.branch", '{"step":1,"status":"open"}', nil, "planner")
assert(string.find(initial, '"ok":true', 1, true) ~= nil, "initial mesh_put failed: " .. initial)

-- Compare-and-swap at version 1 advances to version 2.
local advance = mesh_put("checkpoint.branch", '{"step":2,"status":"verified"}', 1, "verifier")
assert(string.find(advance, '"ok":true', 1, true) ~= nil, "cas advance failed: " .. advance)
assert(string.find(advance, '"version":2', 1, true) ~= nil, "expected version 2: " .. advance)

-- Replaying version 1 must be rejected cleanly by CAS.
local stale = mesh_put("checkpoint.branch", '{"step":99,"status":"stale"}', 1, "late-writer")
assert(string.find(stale, '"ok":false', 1, true) ~= nil, "expected stale CAS failure: " .. stale)

local raised = decision_raise("dec_branch001", "Promote checkpoint step 2?", "coordinator")
assert(string.find(raised, '"ok":true', 1, true) ~= nil, "decision_raise failed: " .. raised)
local answered = decision_answer("dec_branch001", "reviewer", "approved")
assert(string.find(answered, '"ok":true', 1, true) ~= nil, "decision_answer failed: " .. answered)
local dec_json = decision_get("dec_branch001")
assert(type(dec_json) == "string" and string.find(dec_json, "approved", 1, true) ~= nil, "decision_get missing answer")

memory_put("checkpoint_note", "branch checkpoint step 2 verified and approved", "checkpoint,cas", 600000)
local search = memory_search("verified approved", "checkpoint", 3)
assert(string.find(search, "checkpoint_note", 1, true) ~= nil, "memory_search missed checkpoint_note")

local latest = mesh_get("checkpoint.branch")
assert(type(latest) == "string" and string.find(latest, "verified", 1, true) ~= nil, "mesh_get missing verified state")
print("branch_checkpoint ok cas_rejected=true decision=approved")
return latest
