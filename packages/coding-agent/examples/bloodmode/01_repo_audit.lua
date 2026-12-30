-- Audits a repository directory with find/grep, compacts the report, and records it in BM25 memory.
local function check_ok(label, raw)
  if string.find(raw, '"is_error":true', 1, true) ~= nil then
    error(label .. " failed: " .. raw)
  end
  return raw
end

local function json_text_field(raw)
  local start_pos = string.find(raw, '"text":"', 1, true)
  if not start_pos then
    return raw
  end
  local i = start_pos + 8
  local out = {}
  local len = string.len(raw)
  while i <= len do
    local ch = string.sub(raw, i, i)
    if ch == "\\" and i < len then
      local nxt = string.sub(raw, i + 1, i + 1)
      if nxt == "n" then
        out[#out + 1] = "\n"
      elseif nxt == "t" then
        out[#out + 1] = "\t"
      elseif nxt == "r" then
        out[#out + 1] = "\r"
      else
        out[#out + 1] = nxt
      end
      i = i + 2
    elseif ch == '"' then
      break
    else
      out[#out + 1] = ch
      i = i + 1
    end
  end
  return table.concat(out)
end

local top_tools = recall_rank("search files and inspect contents", 3)
local files_raw = check_ok("find", call_tool("find", '{"pattern":"**/*"}'))
local files_text = json_text_field(files_raw)
local file_count = 0
for line in string.gmatch(files_text .. "\n", "([^\n]*)\n") do
  if line ~= "" and not string.find(line, "^%s*$") then
    file_count = file_count + 1
  end
end

local hits_raw = check_ok("grep", call_tool("grep", '{"pattern":"AUDIT_TAG"}'))
local hits_text = json_text_field(hits_raw)
local report = "files=" .. tostring(file_count)
  .. " top_tools=" .. top_tools
  .. "\nhits:\n" .. hits_text
local compact = entropy_compact(report, 512)
memory_put("repo_audit_latest", compact, "audit,repo", 600000)
local saved = memory_get("repo_audit_latest")
assert(type(saved) == "string" and string.find(saved, "files=", 1, true) ~= nil, "memory_get missing audit")
print("repo_audit files=" .. tostring(file_count))
return compact
