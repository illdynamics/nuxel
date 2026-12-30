-- WirePlumber
--
-- SPDX-License-Identifier: MIT
--
-- Nuxel camera portal linking hooks.
--
-- Hook A (linking/find-explicit-target): resolves an explicit client-provided
-- target (GStreamer pipewiresrc sets both target.object and the deprecated
-- node.target string form) into a SiLinkable by name or numeric id.  On this
-- systemwide WirePlumber, bare gst streams have no media.type/media.role, so
-- every heuristic hook skips them; without this resolution prepare-link.lua
-- kills the stream with "target not found".  That broke all three graphical
-- camera apps.
--
-- Hook B (linking/nuxel-camera-fallback): runs after find-best-target and
-- before prepare-link.  When nothing else picked a target, resolve bare /
-- portal-handoff capture streams to the live Nuxel camera source node
-- (org.nuxel.Camera.* Video/Source).  This is what makes the real xdg-desktop-
-- portal Camera contract work: OpenPipeWireRemote hands the app the stolen fd
-- of a PipeWire client carrying pipewire.access=portal,
-- pipewire.access.portal.app_id and pipewire.access.portal.media_roles=Camera;
-- the app creates a bare Stream/Input node on that connection (no media.type,
-- no target), which stock hooks never link.
--
-- Permission semantics stay honest:
--  * host portal clients (app_id == "") are always allowed (matches
--    access-portal.lua's non-sandboxed grant).
--  * sandboxed portal clients (app_id set) are resolved only when the
--    org.freedesktop.impl.portal.PermissionStore devices/camera entry for that
--    app id contains "yes" (queried through the portal-permissionstore plugin
--    when loaded; granted when it is not, matching stock WirePlumber).
--  * non-portal bare capture streams get the camera as this system's implicit
--    single-camera resolution; streams with an explicit audio media.class go
--    to the standard device hooks instead.

lutils = require ("linking-utils")
cutils = require ("common-utils")
log = Log.open_topic ("s-linking")

nuxel_clients_om = ObjectManager {
  Interest {
    type = "client",
  },
}
nuxel_clients_om:activate ()

local function find_client (client_id)
  if not client_id then
    return nil
  end
  for c in nuxel_clients_om:iterate () do
    if tonumber (c["bound-id"]) == client_id then
      return c
    end
  end
  return nil
end

local function stream_client_of (si)
  local node = si:get_associated_proxy ("node")
  if not node then
    return nil, nil
  end
  local cid = tonumber (node.properties ["client.id"])
  return find_client (cid), cid
end

SimpleEventHook {
  name = "linking/find-explicit-target",
  after = { "linking/find-defined-target",
            "linking/find-filter-target" },
  before = { "linking/find-media-role-target",
             "linking/find-default-target",
             "linking/find-best-target" },
  interests = {
    EventInterest {
      Constraint { "event.type", "=", "select-target" },
    },
  },
  execute = function (event)
    local source, om, si, si_props, si_flags, target =
        lutils:unwrap_select_target_event (event)

    -- bypass the hook if the target is already picked up
    if target then
      return
    end

    local explicit = si_props ["target.object"] or si_props ["node.target"]
    if not explicit then
      return
    end

    log:info (si, string.format ("handling item %s: %s (%s), explicit target '%s'",
        tostring (si.id), tostring (si_props ["node.name"]),
        tostring (si_props ["node.id"]), tostring (explicit)))

    local explicit_id = tonumber (explicit)

    for si_target in om:iterate {
      type = "SiLinkable",
      Constraint { "item.factory.name", "c", "si-audio-adapter", "si-node" },
    } do
      local target_props = si_target.properties
      local matched = false

      if target_props ["node.name"] == explicit then
        matched = true
      elseif explicit_id and tonumber (target_props ["node.id"]) == explicit_id then
        matched = true
      end

      if matched then
        log:info (si, string.format ("... explicit target picked: %s (%s)",
            tostring (target_props ["node.name"]),
            tostring (target_props ["node.id"])))
        event:set_data ("target", si_target)
        return
      end
    end

    log:info (si, "... explicit target not resolvable, falling through")
  end
}:register ()

local function portal_camera_allowed (client)
  local props = client.properties
  local app_id = props ["pipewire.access.portal.app_id"]
  if app_id == nil then
    return false, "no app_id"
  end
  local pps = Plugin.find ("portal-permissionstore")
  if not pps then return false, "no permissionstore plugin" end

  local permissions = pps:call ("lookup", "devices", "camera")
  if permissions then
    for key, values in pairs (permissions) do
      if key == app_id then
        for _, v in pairs (values) do
          if v == "yes" then
            return true, "permissionstore yes"
          end
        end
      end
    end
  end
  return false, "permissionstore not granted for '" .. tostring (app_id) .. "'"
end

local function is_portal_camera_client (client)
  if client == nil then
    return false
  end
  local props = client.properties
  if props ["pipewire.access"] ~= "portal" then
    return false
  end
  local roles = props ["pipewire.access.portal.media_roles"]
  if roles == nil then
    return false
  end
  for role in roles:gmatch ("[^,%s]+") do
    if role == "Camera" then
      return true
    end
  end
  return false
end

SimpleEventHook {
  name = "linking/nuxel-camera-fallback",
  after = { "linking/find-best-target" },
  before = { "linking/prepare-link" },
  interests = {
    EventInterest {
      Constraint { "event.type", "=", "select-target" },
    },
  },
  execute = function (event)
    local source, om, si, si_props, si_flags, target =
        lutils:unwrap_select_target_event (event)

    if target then
      return
    end

    -- getTargetDirection returns the direction the TARGET must have:
    -- "output" for capture streams (they consume from a source node).
    local target_direction = cutils.getTargetDirection (si_props)
    if target_direction ~= "output" then
      return
    end
    -- Streams with an explicit media.type were handled by the standard
    -- device hooks above; only bare ones fall through to here.
    if si_props ["media.type"] ~= nil then
      return
    end

    local client, cid = stream_client_of (si)
    local portal = is_portal_camera_client (client)

    if not portal then
      -- Non-portal bare capture stream: nuxel implicit single-camera rule.
      -- Streams that explicitly declare an audio class were already handled
      -- by best-target; a truly bare one gets the camera.
      local mclass = si_props ["media.class"]
      if mclass ~= nil and not (mclass:match ("^Stream/Input/Video") or
                                mclass == "Stream/Input/Unknown") then
        return
      end
    else
      local allowed, why = portal_camera_allowed (client)
      if not allowed then
        log:info (si, string.format (
            "... portal camera client %s denied (%s), no target",
            tostring (cid), tostring (why)))
        return
      end
    end

    for si_target in om:iterate {
      type = "SiLinkable",
      Constraint { "item.factory.name", "c", "si-audio-adapter", "si-node" },
    } do
      local target_node = si_target:get_associated_proxy ("node")
      if not target_node then
        goto skip_linkable
      end
      local tprops = target_node.properties
      local tname = tprops ["node.name"] or ""
      if tprops ["media.class"] == "Video/Source" and
         tname:match ("^org%.nuxel%.Camera") then
        log:info (si, string.format (
            "... nuxel camera fallback picked %s (%s) for client %s%s",
            tostring (tname), tostring (tprops ["node.id"]), tostring (cid),
            portal and " [portal]" or ""))
        event:set_data ("target", si_target)
        return
      end
      ::skip_linkable::
    end

    log:info (si, "... no nuxel camera source available for fallback")
  end
}:register ()

log:info ("nuxel: linking/find-explicit-target + nuxel-camera-fallback hooks registered")

-- An explicit or default target skips the fallback. Check the final choice
-- too, including replacement nodes created immediately after revocation.
SimpleEventHook {
  name = "linking/nuxel-camera-permission",
  after = { "linking/nuxel-camera-fallback" },
  before = { "linking/prepare-link" },
  interests = {
    EventInterest { Constraint { "event.type", "=", "select-target" } },
  },
  execute = function (event)
    local _, _, si, _, _, target = lutils:unwrap_select_target_event (event)
    if not target then return end
    local node = target:get_associated_proxy ("node")
    if not node or node.properties["media.class"] ~= "Video/Source" or
        node.properties["media.role"] ~= "Camera" then return end
    local client = stream_client_of (si)
    if client then
      local props = client.properties
      local direct = props["pipewire.sec.flatpak"] == "true"
      local aid = props["pipewire.access.portal.app_id"]
      if not direct and not aid and props["pipewire.access"] ~= "portal" and
          not props["pipewire.access.portal.media_roles"] then return end
      if not (direct and aid == "") and portal_camera_allowed (client) then return end
    end
    event:set_data ("target", nil)
    log:notice (si, "Nuxel camera link denied")
  end
}:register ()
