-- Run with Lua 5.3+ from this directory. Exercise the shipped callbacks.
local changed, hooks = nil, {}
local store = {
  connect = function (_, event, fn) assert(event == "changed") changed = fn end,
  call = function (self) return self.permissions end,
}
Plugin = { find = function () return store end }
Log = { open_topic = function () return { notice = function () end, info = function () end } end }
Interest = function (t) return t end
Constraint, EventInterest = Interest, Interest
ObjectManager = function ()
  return {
    items = {},
    activate = function () end, connect = function () end,
    iterate = function (self) return coroutine.wrap(function ()
      for _, item in ipairs(self.items) do coroutine.yield(item) end
    end) end,
  }
end
local function client(id, aid, direct)
  return { ["bound-id"] = id, permissions = {},
    properties = {
      ["pipewire.sec.flatpak"] = direct and "true" or nil,
      ["pipewire.access.portal.app_id"] = aid,
      ["pipewire.access.portal.media_roles"] = "Camera",
    },
    update_permissions = function (self, changes)
      for k,v in pairs(changes) do self.permissions[k] = v end
    end,
  }
end
local function stream(cid, kind)
  return { properties = { ["client.id"]=cid, ["media.class"]="Stream/Input/"..kind },
    request_destroy = function (self) self.destroyed = true end }
end
dofile("access-portal.lua")
local direct, portal = client(7, "org.example.Direct", true), client(8, "org.example.Portal")
local video, audio, other = stream(7,"Video"), stream(7,"Audio"), stream(8,"Video")
nodes_om.items = {{["bound-id"]=42}}
kill_streams_om.items = {video, audio, other}
clients_om.items = {direct, portal}
local grants = {["org.example.Portal"]={"yes"}}
changed(nil, "devices", "microphone", false, {})
assert(not video.destroyed and not other.destroyed)
changed(nil, "devices", "camera", false, grants)
assert(video.destroyed and not audio.destroyed and not other.destroyed)
assert(direct.permissions[42]=="-" and not direct.permissions[7])
assert(portal.permissions[42]=="all")
changed(nil, "devices", "camera", true, nil)
assert(other.destroyed and portal.permissions[42]=="-")
package.loaded["linking-utils"] = {unwrap_select_target_event=function(_,e)
  return nil,nil,e.si,nil,nil,e.target
end}
package.loaded["common-utils"] = {}
SimpleEventHook = function (hook)
  hook.register = function () hooks[hook.name] = hook.execute end
  return hook
end
dofile("find-explicit-target.lua")
nuxel_clients_om.items = clients_om.items
store.permissions = grants
local function allowed(node)
  local e = {
    si={get_associated_proxy=function () return node end},
    target={get_associated_proxy=function ()
      return {properties={["media.class"]="Video/Source", ["media.role"]="Camera"}}
    end},
    set_data=function (self,k,v) self[k]=v end,
  }
  hooks["linking/nuxel-camera-permission"](e)
  return e.target ~= nil
end
assert(not allowed(video) and allowed(other))
grants["org.example.Direct"]={"yes"}
assert(allowed(video))
local host = client(9)
table.insert(clients_om.items, host)
local props = host.properties
local capture = stream(9,"Video")
props["pipewire.access.portal.media_roles"] = nil
props["pipewire.access"] = "unrestricted"
props["application.name"] = "nuxel-isp"
for _, uid in ipairs({"1000", "unknown"}) do
  props["pipewire.sec.uid"] = uid
  updateClientPermissions(host, grants)
  assert(host.permissions[42] == "-" and not host.permissions[9])
  assert(not allowed(capture))
end
props["pipewire.access.portal.is_portal"] = "true"
props["portal.monitor"] = "Camera"
updateClientPermissions(host, grants)
assert(host.permissions[42] == "r" and not allowed(capture))
props["pipewire.access.portal.is_portal"] = nil
props["portal.monitor"] = nil
props["pipewire.sec.uid"] = "0"
host.permissions = {}
updateClientPermissions(host, grants)
assert(not host.permissions[42] and allowed(capture))
props["pipewire.sec.uid"] = "1000"
props["pipewire.access.portal.app_id"] = ""
grants[""] = {"yes"}
assert(not allowed(capture))
props["pipewire.access.portal.media_roles"] = "Screen"
assert(not allowed(capture))
props["pipewire.access.portal.media_roles"] = "Screen, Camera"
updateClientPermissions(host, grants)
assert(host.permissions[42]=="all" and allowed(capture))
props["pipewire.sec.flatpak"] = "true"
assert(not allowed(capture))
store.permissions = nil
assert(not allowed(video) and not allowed(other))
print("Camera access and relink tests passed")
