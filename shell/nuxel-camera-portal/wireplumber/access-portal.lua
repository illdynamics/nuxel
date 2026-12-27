MEDIA_ROLE_NONE = 0
MEDIA_ROLE_CAMERA = 1 << 0

log = Log.open_topic ("s-client")

-- Nuxel patch: permission updates alone do not tear down active links on this
-- PipeWire/WirePlumber version.  When a portal client's camera access is
-- revoked (or it connects without permission), destroy its live consumer
-- streams server-side so frames actually stop.
kill_streams_om = ObjectManager {
  Interest {
    type = "node",
  },
}

function destroyClientStreams (client_id)
  local killed = 0
  -- Nuxel fix: an ObjectManager { Interest { type = "node" } } yields the
  -- node proxies themselves, NOT WpSiLinkable objects, so the previous
  -- si:get_associated_proxy("node") call raised "attempt to call a nil value"
  -- and live portal streams were never torn down on revocation.  Read the
  -- node proxy's properties directly.
  for node in kill_streams_om:iterate () do
    local props = node.properties
    local cid = tonumber (props and props ["client.id"])
    local nname = (props and props ["node.name"]) or ""
    local mclass = props and props ["media.class"]
    if cid == client_id and not nname:match ("^org%.nuxel%.Camera") and
       (mclass == nil or mclass:match ("^Stream/Input/Video") or
        mclass == "Stream/Input/Unknown" or mclass:match ("/Video$")) then
      log:notice (node, string.format (
          "nuxel access-portal: destroying stream %s (%s) of revoked/denied client %d",
          tostring (nname), tostring (props and props ["node.id"]), cid))
      node:request_destroy ()
      killed = killed + 1
    end
  end
  return killed
end

function hasPermission (permissions, app_id, lookup)
  if permissions then
    for key, values in pairs(permissions) do
      if key == app_id then
        for _, v in pairs(values) do
          if v == lookup then
            return true
          end
        end
      end
    end
  end
  return false
end

function parseMediaRoles (media_roles_str)
  local media_roles = MEDIA_ROLE_NONE
  for role in media_roles_str:gmatch('[^,%s]+') do
    if role == "Camera" then
      media_roles = media_roles | MEDIA_ROLE_CAMERA
    end
  end
  return media_roles
end

function setPermissions (client, allow_client, allow_nodes)
  local client_id = client["bound-id"]
  log:info(client, "Granting ALL access to client " .. client_id)

  -- Update permissions on client
  client:update_permissions { [client_id] = allow_client and "all" or "-" }

  -- Update permissions on camera source nodes
  for node in nodes_om:iterate() do
    local node_id = node["bound-id"]
    client:update_permissions { [node_id] = allow_nodes and "all" or "-" }
  end

  -- Nuxel patch: stop live frames when access is not granted.
  if not (allow_client and allow_nodes) then
    destroyClientStreams (client_id)
  end
end

function updateClientPermissions (client, permissions)
  local client_id = client["bound-id"]
  local str_prop = nil
  local app_id = nil
  local media_roles = nil
  local allowed = false

  -- Make sure the client is not the portal itself
  str_prop = client.properties["pipewire.access.portal.is_portal"]
  if str_prop == "yes" then
    log:info (client, "client is the portal itself")
    return
  end

  -- Make sure the client has a portal app Id
  str_prop = client.properties["pipewire.access.portal.app_id"]
  if str_prop == nil then
    log:info (client, "Portal managed client did not set app_id")
    return
  end
  if str_prop == "" then
    -- Nuxel patch: xdg-desktop-portal sets app_id "" for host (non-sandboxed)
    -- apps; the portal permission store still records a grant/deny under the
    -- "" identity (the frontend's own AccessCamera/OpenPipeWireRemote gate).
    -- Previously this path unconditionally granted, so revoking the host
    -- camera permission left a live portal-fd stream running.  Honour the
    -- store for "" exactly like any other app_id; when the store is
    -- unavailable (nil) keep the old permissive behaviour for host clients.
    if permissions == nil then
      log:info (client, "non-sandboxed client, no permission store; allowing")
      setPermissions (client, true, true)
      return
    end
    local host_allowed = hasPermission (permissions, "", "yes")
    log:info (client, "non-sandboxed client, store decision: " .. tostring (host_allowed))
    setPermissions (client, host_allowed, host_allowed)
    return
  end
  app_id = str_prop

  -- Make sure the client has portal media roles
  str_prop = client.properties["pipewire.access.portal.media_roles"]
  if str_prop == nil then
  log:info (client, "Portal managed client did not set media_roles")
    return
  end
  media_roles = parseMediaRoles (str_prop)
  if (media_roles & MEDIA_ROLE_CAMERA) == 0 then
    log:info (client, "Ignoring portal check for clients without camera role")
    return
  end

  -- Update permissions
  allowed = hasPermission (permissions, app_id, "yes")

  log:info (client, "setting permissions: " .. tostring(allowed))
  setPermissions (client, allowed, allowed)
end

-- Create portal clients object manager
-- Nuxel patch: match ANY client carrying a portal app_id, not only clients the
-- daemon tagged pipewire.access=portal.  xdg-desktop-portal hands the app a
-- stolen core fd; that connection inherits the portal daemon's credentials and
-- module-access classifies it unrestricted/flatpak, so the access="portal" tag
-- is unreliable (it also dies with the daemon's session-bus pid tracking after
-- a portal restart).  pipewire.access.portal.app_id is set by the portal on
-- every handoff connection and is the reliable marker.
clients_om = ObjectManager {
  Interest {
    type = "client",
  }
}

-- Set permissions to portal clients from the permission store if loaded
pps_plugin = Plugin.find("portal-permissionstore")
if pps_plugin then
  nodes_om = ObjectManager {
    Interest {
      type = "node",
      Constraint { "media.role", "=", "Camera" },
      Constraint { "media.class", "=", "Video/Source" },
    }
  }
  nodes_om:activate()

  clients_om:connect("object-added", function (om, client)
    local new_perms = pps_plugin:call("lookup", "devices", "camera");
    updateClientPermissions (client, new_perms)
  end)

  nodes_om:connect("object-added", function (om, node)
    local new_perms = pps_plugin:call("lookup", "devices", "camera");
    for client in clients_om:iterate() do
      updateClientPermissions (client, new_perms)
    end
  end)

  pps_plugin:connect("changed", function (p, table, id, deleted, permissions)
    if table == "devices" or id == "camera" then
      -- Nuxel patch: the Wp Interest Constraint { "pipewire.access.portal.app_id",
      -- "=", "" } matches no client for the host (unidentified) app id, so a
      -- permission change/revocation for "" never reached its portal client.
      -- Iterate every client and compare the app id in Lua instead.
      local want = {}
      for app_id, _ in pairs(permissions) do want[app_id] = true end
      for client in clients_om:iterate() do
        local aid = client.properties["pipewire.access.portal.app_id"]
        if aid ~= nil and want[aid] then
          updateClientPermissions (client, permissions)
        end
      end
    end
  end)
else
  -- Otherwise, just set all permissions to all portal clients
  clients_om:connect("object-added", function (om, client)
    local id = client["bound-id"]
    log:info(client, "Granting ALL access to client " .. id)
    client:update_permissions { ["any"] = "all" }
  end)
end

kill_streams_om:activate()
clients_om:activate()
