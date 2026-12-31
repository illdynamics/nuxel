#!/bin/bash
# SCOOPAGEDDON R3 sanitized from Fedora ~/.local/bin/vibetunnel-systemd (hard-coded user home replaced).
# VibeTunnel Systemd Wrapper Script
# This script finds and executes vibetunnel for the current user

# Function to log messages
log_info() {
    echo "[INFO] $1" >&2
}

log_error() {
    echo "[ERROR] $1" >&2
}

# Preserve the invoking user environment
: "${USER:=$(id -un)}"
export USER

# Try to find vibetunnel in various ways
find_vibetunnel() {
    # Method 1: Check if vibetunnel is in PATH
    if command -v vibetunnel >/dev/null 2>&1; then
        log_info "Found vibetunnel in PATH"
        vibetunnel "$@"
        return $?
    fi

    # Method 2: Check for nvm installations
    if [ -d "${HOME}/.nvm" ]; then
        log_info "Checking nvm installation for the current user"
        export NVM_DIR="${HOME}/.nvm"
        # shellcheck source=/dev/null
        [ -s "$NVM_DIR/nvm.sh" ] && . "$NVM_DIR/nvm.sh"
        if command -v vibetunnel >/dev/null 2>&1; then
            log_info "Found vibetunnel via nvm"
            vibetunnel "$@"
            return $?
        fi
    fi

    # Method 3: Check for fnm installations
    if [ -d "${HOME}/.local/share/fnm" ] && [ -x "${HOME}/.local/share/fnm/fnm" ]; then
        log_info "Checking fnm installation for the current user"
        export FNM_DIR="${HOME}/.local/share/fnm"
        export PATH="${HOME}/.local/share/fnm:$PATH"
        export SHELL="/bin/bash"  # Force shell for fnm
        # Initialize fnm with explicit shell and use the default node version
        eval "$("${HOME}/.local/share/fnm/fnm" env --shell bash)" 2>/dev/null || true
        # Try to use the default node version or current version
        "${HOME}/.local/share/fnm/fnm" use default >/dev/null 2>&1 || "${HOME}/.local/share/fnm/fnm" use current >/dev/null 2>&1 || true
        if command -v vibetunnel >/dev/null 2>&1; then
            log_info "Found vibetunnel via fnm"
            vibetunnel "$@"
            return $?
        fi
    fi

    # Method 4: Check common global npm locations
    for npm_bin in "/usr/local/bin/npm" "/usr/bin/npm" "${HOME}/.local/bin/npm"; do
        if [ -x "$npm_bin" ]; then
            log_info "Trying npm global with $npm_bin"
            NPM_PREFIX=$("$npm_bin" config get prefix 2>/dev/null)
            if [ -n "$NPM_PREFIX" ] && [ -x "$NPM_PREFIX/bin/vibetunnel" ]; then
                log_info "Found vibetunnel via npm global: $NPM_PREFIX/bin/vibetunnel"
                "$NPM_PREFIX/bin/vibetunnel" "$@"
                return $?
            fi
        fi
    done

    # Method 5: Try to run with node directly using global npm package
    for node_bin in "/usr/local/bin/node" "/usr/bin/node" "${HOME}/.local/bin/node"; do
        if [ -x "$node_bin" ]; then
            for script_path in "/usr/local/lib/node_modules/vibetunnel/dist/cli.js" "/usr/lib/node_modules/vibetunnel/dist/cli.js"; do
                if [ -f "$script_path" ]; then
                    log_info "Running vibetunnel via node: $node_bin $script_path"
                    "$node_bin" "$script_path" "$@"
                    return $?
                fi
            done
        fi
    done

    log_error "Could not find vibetunnel installation for the current user"
    log_error "Please ensure vibetunnel is installed globally: npm install -g vibetunnel"
    return 1
}

# Execute the function with all arguments
find_vibetunnel "$@"
