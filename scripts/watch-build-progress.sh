#!/usr/bin/env bash
set -euo pipefail

build_dir="${1:-${BUILD_DIR:-$HOME/handai-build}/buildroot}"
status_file="${2:-/tmp/handai-build-progress.json}"
eta_state_file="${status_file%.json}.eta"
last_percent=0
last_change_time=$(date +%s)
# A conservative initial estimate; real progress samples continuously refine it.
seconds_per_percent=90

json_status()
{
	local percent="$1"
	local phase="$2"
	local now finish_epoch eta_seconds
	now=$(date +%s)

	if [ "$percent" -ge 100 ]; then
		finish_epoch="$now"
		eta_seconds=0
	elif [ "$percent" -gt "$last_percent" ] && [ "$last_percent" -gt 0 ]; then
		local elapsed delta measured
		elapsed=$((now - last_change_time))
		delta=$((percent - last_percent))
		measured=$((elapsed / delta))
		[ "$measured" -lt 5 ] && measured=5
		# Exponential smoothing prevents package-size spikes from making the ETA jump.
		seconds_per_percent=$(((seconds_per_percent * 3 + measured) / 4))
		eta_seconds=$(((100 - percent) * seconds_per_percent))
		finish_epoch=$((now + eta_seconds))
	elif [ "$last_percent" -gt 0 ]; then
		eta_seconds=$(((100 - percent) * seconds_per_percent))
		finish_epoch=$((last_change_time + eta_seconds))
		[ "$finish_epoch" -lt "$now" ] && finish_epoch="$now"
	else
		eta_seconds=$(((100 - percent) * seconds_per_percent))
		finish_epoch=$((now + eta_seconds))
	fi

	if [ "$percent" -ne "$last_percent" ]; then
		last_percent="$percent"
		last_change_time="$now"
	fi

	printf '%d %d %d\n' "$last_percent" "$last_change_time" \
		"$seconds_per_percent" >"${eta_state_file}.tmp"
	mv "${eta_state_file}.tmp" "$eta_state_file"

	printf '{"percent":%d,"phase":"%s","finishEpoch":%d}\n' \
		"$percent" "${phase//\"/\\\"}" "$finish_epoch" >"${status_file}.tmp"
	mv "${status_file}.tmp" "$status_file"
}

if [ -r "$eta_state_file" ]; then
	read -r last_percent last_change_time seconds_per_percent <"$eta_state_file" || true
fi

while pgrep -f "[m]ake.*${build_dir}" >/dev/null ||
	[ ! -e "$build_dir/output/images/sdcard.img" ]; do
	if [ -e "$build_dir/output/images/sdcard.img" ]; then
		json_status 100 "SD-Image fertig"
		exit 0
	fi

	done_count=$(find "$build_dir/output/build" -mindepth 2 \
		-name .stamp_target_installed 2>/dev/null | wc -l)
	configured_count=$(find "$build_dir/output/build" -mindepth 2 \
		-name .stamp_configured 2>/dev/null | wc -l)

	if [ "$done_count" -gt 0 ]; then
		percent=$((35 + done_count))
		[ "$percent" -gt 94 ] && percent=94
		phase="Zielpakete: ${done_count} installiert"
	elif [ "$configured_count" -gt 8 ]; then
		percent=$((10 + configured_count / 2))
		[ "$percent" -gt 34 ] && percent=34
		phase="Toolchain und Pakete: ${configured_count} konfiguriert"
	else
		percent=$((configured_count + 2))
		phase="Build-Toolchain wird vorbereitet"
	fi

	json_status "$percent" "$phase"
	sleep 2
done

json_status 0 "Build wurde beendet"
