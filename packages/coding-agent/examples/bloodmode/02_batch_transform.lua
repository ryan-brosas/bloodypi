-- Reads matching fixture files in batch, applies a deterministic edit, and writes a summary manifest.
local function check_ok(label, raw)
  if string.find(raw, '"is_error":true', 1, true) ~= nil then
    error(label .. " failed: " .. raw)
  end
  return raw
end

local function json_escape(s)
  s = string.gsub(s, "\\", "\\\\")
  s = string.gsub(s, '"', '\\"')
  s = string.gsub(s, "\n", "\\n")
  s = string.gsub(s, "\r", "\\r")
  s = string.gsub(s, "\t", "\\t")
  return '"' .. s .. '"'
end

local targets = { "alpha.txt", "beta.txt" }
local updated = {}

for _, path in ipairs(targets) do
  local read_raw = check_ok("read " .. path, call_tool("read", '{"path":' .. json_escape(path) .. '}'))
  if string.find(read_raw, "DRAFT", 1, true) ~= nil then
    local edit_args = '{"path":' .. json_escape(path)
      .. ',"edits":[{"oldText":"DRAFT","newText":"READY"}]}'
    check_ok("edit " .. path, call_tool("edit", edit_args))
    updated[#updated + 1] = path
  end
end

local manifest = "transformed=" .. tostring(#updated) .. "\n" .. table.concat(updated, "\n") .. "\n"
check_ok("write manifest", call_tool("write", '{"path":"transform-manifest.txt","content":' .. json_escape(manifest) .. '}'))
print("batch_transform updated=" .. tostring(#updated))
return manifest
