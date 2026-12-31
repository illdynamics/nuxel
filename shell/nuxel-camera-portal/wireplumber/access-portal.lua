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
    if cid == client_id and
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
  local props = client.properties
  local aid = props["pipewire.access.portal.app_id"]
  local roles = props["pipewire.access.portal.media_roles"]
  local direct = props["pipewire.sec.flatpak"] == "true"
  if direct then
    -- A direct Flatpak connection may also carry audio. Limit only the
    -- camera source and video streams, leaving client permissions intact.
    local ok = aid and aid ~= "" and hasPermission (permissions, aid, "yes")
    for node in nodes_om:iterate () do
      client:update_permissions { [node["bound-id"]] = ok and "rx" or "-" }
    end
    if not ok then destroyClientStreams (client_id) end
    return
  end
  -- The desktop portal monitors availability separately from camera
  -- handoffs. Discovery needs read access only, never a capture link.
  local marker = props["pipewire.access.portal.is_portal"]
  if (marker == "true" or marker == "yes") and props["portal.monitor"] == "Camera"
      and not aid and not roles then
    for node in nodes_om:iterate () do
      client:update_permissions { [node["bound-id"]] = "r" }
    end
    return
  end
  if aid ~= nil and roles and (parseMediaRoles (roles) & MEDIA_ROLE_CAMERA) ~= 0 then
    local ok = aid ~= nil and hasPermission (permissions, aid, "yes")
    setPermissions (client, ok, ok)
  elseif tonumber (props["pipewire.sec.uid"]) ~= 0 or aid or roles or
      props["pipewire.access"] == "portal" then
    -- A host client has no application decision. Deny only the camera
    -- source. Audio and screen sharing on the same core must keep working.
    for node in nodes_om:iterate () do
      client:update_permissions { [node["bound-id"]] = "-" }
    end
  end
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
    if table == "devices" and id == "camera" then
      -- Removed entries are revocations too.
      for client in clients_om:iterate() do
        updateClientPermissions (client, not deleted and permissions or {})
      end
    end
  end)
else
  log:warning ("Camera permission store unavailable")
end

kill_streams_om:activate()
clients_om:activate()
