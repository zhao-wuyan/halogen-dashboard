//! Host hardware: static configuration plus a 2 s sample of CPU, RAM, GPU, VRAM and NPU.
//!
//! Everything comes from the host's `/sys` and `/proc`, which the dashboard container sees
//! read-only without extra mounts. RAM is reported two ways on purpose: on a unified-memory
//! box the model files (weights and the n-gram table) live in the page cache, so
//! `MemTotal - MemAvailable` hides them. `used_phys` (`MemTotal - MemFree`) is the honest
//! "how much RAM is not free" number and is the headline; `app` is the reclaimable-excluded
//! figure tools like `free` print.
use crate::types::now_ms;
use anyhow::Result;
use serde::{Deserialize, Serialize};
use std::{collections::VecDeque, fs, path::Path};
use sysinfo::{CpuRefreshKind, MemoryRefreshKind, RefreshKind, System};

const SERIES_LEN: usize = 150; // 2 s × 5 min

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct HostConfig {
    pub cpu_model: String,
    pub cpu_cores: usize,
    pub cpu_threads: usize,
    pub cpu_max_mhz: f64,
    pub mem_total: u64,
    pub swap_total: u64,
    pub board: String,
    pub bios: String,
    pub vendor: String,
    pub kernel: String,
    pub gpu_model: String,
    pub gpu_driver: String,
    pub vram_total: u64,
    pub gtt_total: u64,
    pub npu_model: String,
    pub npu_fw: String,
    pub npu_driver: String,
    pub npu_pci: String,
    pub disk: String,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct HostNow {
    pub t: i64,
    pub cpu_pct: Option<f64>,
    pub cpu_mhz: Option<f64>,
    pub cpu_temp_c: Option<f64>,
    pub load1: f64,
    pub load5: f64,
    pub load15: f64,
    /// Not-free RAM: `MemTotal - MemFree`, page cache included.
    pub mem_used_phys: u64,
    /// `MemTotal - MemAvailable`, page cache excluded (what `free` calls used).
    pub mem_app: u64,
    /// `mem_used_phys - mem_app`: model files and other page cache.
    pub mem_cache: u64,
    pub mem_total: u64,
    pub mem_available: u64,
    pub swap_used: u64,
    pub swap_total: u64,
    pub gpu_pct: Option<f64>,
    pub gpu_power_w: Option<f64>,
    pub gpu_temp_c: Option<f64>,
    pub gpu_mhz: Option<f64>,
    pub vram_used: Option<u64>,
    pub vram_total: Option<u64>,
    pub gtt_used: Option<u64>,
    pub gtt_total: Option<u64>,
    pub npu_status: Option<String>,
    /// Share of the last sampling period the NPU was powered on, 0..1.
    pub npu_active_pct: Option<f64>,
}

/// One sparkline point; percentages are 0..1 where they are ratios.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct HostPoint {
    pub t: i64,
    pub cpu: Option<f64>,
    pub mem: Option<f64>,
    pub gpu: Option<f64>,
    pub gtt: Option<f64>,
    pub npu: Option<f64>,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Host {
    pub config: HostConfig,
    pub now: HostNow,
    pub series: Vec<HostPoint>,
}

fn read_str(path: impl AsRef<Path>) -> Option<String> {
    fs::read_to_string(path).ok().map(|s| s.trim().to_owned()).filter(|s| !s.is_empty())
}

fn read_u64(path: impl AsRef<Path>) -> Option<u64> {
    read_str(path)?.parse().ok()
}

fn read_f64(path: impl AsRef<Path>) -> Option<f64> {
    read_str(path)?.parse().ok()
}

/// Temperature (°C) and power (W) of a hwmon chip, found by its `name` file so the
/// `hwmonN` numbering may move between kernels without breaking us.
fn hwmon(name: &str) -> (Option<f64>, Option<f64>) {
    let Ok(entries) = fs::read_dir("/sys/class/hwmon") else {
        return (None, None);
    };
    for entry in entries.flatten() {
        let dir = entry.path();
        if read_str(dir.join("name")).as_deref() != Some(name) {
            continue;
        }
        let temp = read_f64(dir.join("temp1_input")).map(|v| v / 1000.0);
        let power = read_f64(dir.join("power1_average"))
            .or_else(|| read_f64(dir.join("power1_input")))
            .map(|v| v / 1_000_000.0);
        return (temp, power);
    }
    (None, None)
}

/// The DRM card that exposes amdgpu's `gpu_busy_percent`.
fn gpu_dir() -> Option<std::path::PathBuf> {
    let entries = fs::read_dir("/sys/class/drm").ok()?;
    for entry in entries.flatten() {
        let device = entry.path().join("device");
        if device.join("gpu_busy_percent").exists() {
            return Some(device);
        }
    }
    None
}

/// Strix Halo shares a PCI device ID across several Radeon models. libdrm's
/// amdgpu.ids identifies the retail model by device ID *and* revision.
fn gpu_model_name(vendor: Option<&str>, device: Option<&str>, revision: Option<&str>) -> String {
    fn pci_hex(s: &str) -> Option<u16> {
        let s = s.trim();
        u16::from_str_radix(s.strip_prefix("0x").or_else(|| s.strip_prefix("0X")).unwrap_or(s), 16).ok()
    }

    let vendor = vendor.and_then(pci_hex);
    let device = device.and_then(pci_hex);
    let revision = revision.and_then(pci_hex);
    match (vendor, device, revision) {
        (Some(0x1002), Some(0x1586), Some(0xc1 | 0xd1)) => "AMD Radeon 8060S".into(),
        (Some(0x1002), Some(0x1586), Some(0xc2 | 0xc4 | 0xd2 | 0xd4)) => "AMD Radeon 8050S".into(),
        (Some(0x1002), Some(0x1586), Some(0xd5)) => "AMD Radeon 8040S".into(),
        (Some(0x1002), Some(0x1586), _) => "AMD Radeon · Strix Halo (1002:1586)".into(),
        (Some(0x1002), Some(d), _) => format!("AMD Radeon (1002:{d:04x})"),
        (Some(0x1002), None, _) => "AMD Radeon".into(),
        (Some(v), Some(d), _) => format!("PCI GPU ({v:04x}:{d:04x})"),
        _ => String::new(),
    }
}

/// Current core clock from `pp_dpm_sclk` (the line marked with `*`).
fn gpu_clock(device: &Path) -> Option<f64> {
    let text = fs::read_to_string(device.join("pp_dpm_sclk")).ok()?;
    let line = text.lines().find(|l| l.trim_end().ends_with('*'))?;
    let value = line.split(':').nth(1)?.trim().trim_end_matches('*').trim();
    let number: String = value.chars().take_while(|c| c.is_ascii_digit() || *c == '.').collect();
    number.parse().ok()
}

/// NPU state: `runtime_status` plus the powered-on share of the last interval,
/// derived from the cumulative `runtime_active_time` / `runtime_suspended_time`.
#[derive(Default)]
struct NpuSampler {
    prev: Option<(i64, u64, u64)>,
}

const NPU_POWER: &str = "/sys/class/accel/accel0/device/power";

impl NpuSampler {
    fn sample(&mut self, t: i64) -> (Option<String>, Option<f64>) {
        let status = read_str(format!("{NPU_POWER}/runtime_status"));
        let active = read_u64(format!("{NPU_POWER}/runtime_active_time"));
        let suspended = read_u64(format!("{NPU_POWER}/runtime_suspended_time"));
        let share = match (self.prev, active, suspended) {
            (Some((pt, pa, ps)), Some(a), Some(s)) if (a + s) > (pa + ps) => {
                let wall = (a + s) - (pa + ps);
                let on = a.saturating_sub(pa);
                let _ = pt;
                Some((on as f64 / wall as f64).clamp(0.0, 1.0))
            }
            _ => None,
        };
        if let (Some(a), Some(s)) = (active, suspended) {
            self.prev = Some((t, a, s));
        }
        (status, share)
    }
}

pub struct HostSampler {
    sys: System,
    config: HostConfig,
    series: VecDeque<HostPoint>,
    npu: NpuSampler,
}

impl HostSampler {
    pub fn new() -> Result<Self> {
        let mut sys = System::new_with_specifics(
            RefreshKind::nothing()
                .with_cpu(CpuRefreshKind::everything())
                .with_memory(MemoryRefreshKind::everything()),
        )?;
        sys.refresh_cpu_all();
        sys.refresh_memory();
        // A second refresh gives sysinfo a delta to compute usage from.
        sys.refresh_cpu_specifics(CpuRefreshKind::everything());

        let gpu = gpu_dir();
        let gtt_total = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_gtt_total"))).unwrap_or(0);
        let vram_total = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_vram_total"))).unwrap_or(0);
        let gpu_model = gpu.as_ref().map(|d| {
            gpu_model_name(
                read_str(d.join("vendor")).as_deref(),
                read_str(d.join("device")).as_deref(),
                read_str(d.join("revision")).as_deref(),
            )
        }).unwrap_or_default();
        let gpu_driver = gpu
            .as_ref()
            .and_then(|d| fs::read_link(d.join("driver")).ok())
            .and_then(|p| p.file_name().map(|n| n.to_string_lossy().into_owned()))
            .unwrap_or_default();

        let npu_dir = "/sys/class/accel/accel0/device";
        let npu_pci = fs::read_link("/sys/class/accel/accel0")
            .ok()
            .map(|p| p.to_string_lossy().into_owned())
            .and_then(|p| p.split('/').rev().find(|s| s.starts_with("0000:")).map(str::to_owned))
            .unwrap_or_default();
        let npu_driver = fs::read_link(format!("{npu_dir}/driver"))
            .ok()
            .and_then(|p| p.file_name().map(|n| n.to_string_lossy().into_owned()))
            .unwrap_or_default();
        // The XDNA driver reports the firmware but not the architecture or topology;
        // xrt-smi has those (aie2p, 6×8), so name the silicon we know.
        let npu_model = if npu_driver == "amdxdna" { "AMD XDNA (Strix Halo)".to_owned() } else { String::new() };

        let config = HostConfig {
            cpu_model: sys.cpus().first().map(|c| c.brand().trim().to_owned()).unwrap_or_default(),
            cpu_cores: read_str("/proc/cpuinfo")
                .and_then(|s| {
                    s.lines().find_map(|l| {
                        l.strip_prefix("cpu cores").and_then(|v| v.split(':').nth(1)).and_then(|v| v.trim().parse().ok())
                    })
                })
                .unwrap_or_else(|| System::physical_core_count().unwrap_or(0)),
            cpu_threads: sys.cpus().len(),
            cpu_max_mhz: read_f64("/sys/devices/system/cpu/cpu0/cpufreq/cpuinfo_max_freq").map(|v| v / 1000.0).unwrap_or(0.0),
            mem_total: sys.total_memory(),
            swap_total: sys.total_swap(),
            board: read_str("/sys/class/dmi/id/board_name").or_else(|| read_str("/sys/class/dmi/id/product_name")).unwrap_or_default(),
            bios: read_str("/sys/class/dmi/id/bios_version").unwrap_or_default(),
            vendor: read_str("/sys/class/dmi/id/board_vendor").unwrap_or_default(),
            kernel: read_str("/proc/version")
                .map(|s| s.split_whitespace().nth(2).unwrap_or_default().to_owned())
                .unwrap_or_default(),
            gpu_model,
            gpu_driver,
            vram_total,
            gtt_total,
            npu_model,
            npu_fw: read_str(format!("{npu_dir}/fw_version")).unwrap_or_default(),
            npu_driver,
            npu_pci,
            disk: match (read_str("/sys/class/nvme/nvme0/model"), read_str("/sys/class/nvme/nvme0/firmware_rev")) {
                (Some(m), Some(f)) => format!("{m} (fw {f})"),
                (Some(m), None) => m,
                _ => String::new(),
            },
        };

        let mut series = VecDeque::with_capacity(SERIES_LEN);
        for _ in 0..SERIES_LEN {
            series.push_back(HostPoint::default());
        }
        // Drop the placeholder points: the series starts empty and fills as we sample.
        series.clear();

        Ok(Self { sys, config, series, npu: NpuSampler::default() })
    }

    /// Take a reading and append it to the 5 minute ring.
    pub fn sample(&mut self) -> Host {
        let t = now_ms();
        self.sys.refresh_cpu_specifics(CpuRefreshKind::everything());
        self.sys.refresh_memory();

        let meminfo = fs::read_to_string("/proc/meminfo").unwrap_or_default();
        let field = |name: &str| -> Option<u64> {
            meminfo.lines().find_map(|l| {
                let (key, rest) = l.split_once(':')?;
                if key != name {
                    return None;
                }
                let kib: u64 = rest.split_whitespace().next()?.parse().ok()?;
                Some(kib * 1024)
            })
        };
        let mem_total = field("MemTotal").unwrap_or_else(|| self.sys.total_memory());
        let mem_free = field("MemFree").unwrap_or(0);
        let mem_available = field("MemAvailable").unwrap_or_else(|| self.sys.available_memory());
        let used_phys = mem_total.saturating_sub(mem_free);
        let app = mem_total.saturating_sub(mem_available);

        let freqs: Vec<f64> = self.sys.cpus().iter().map(|c| c.frequency() as f64).filter(|f| *f > 0.0).collect();
        let cpu_mhz = if freqs.is_empty() { None } else { Some(freqs.iter().sum::<f64>() / freqs.len() as f64) };

        let (cpu_temp, _) = hwmon("k10temp");
        let gpu = gpu_dir();
        let (gpu_temp, gpu_power) = hwmon("amdgpu");
        let gpu_pct = gpu.as_ref().and_then(|d| read_f64(d.join("gpu_busy_percent")));
        let gpu_mhz = gpu.as_deref().and_then(gpu_clock);
        let vram_used = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_vram_used")));
        let vram_total = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_vram_total")));
        let gtt_used = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_gtt_used")));
        let gtt_total = gpu.as_ref().and_then(|d| read_u64(d.join("mem_info_gtt_total")));

        let (npu_status, npu_active_pct) = self.npu.sample(t);
        let load = System::load_average().unwrap_or_default();

        let now = HostNow {
            t,
            cpu_pct: Some(self.sys.global_cpu_usage() as f64),
            cpu_mhz,
            cpu_temp_c: cpu_temp,
            load1: load.one,
            load5: load.five,
            load15: load.fifteen,
            mem_used_phys: used_phys,
            mem_app: app,
            mem_cache: used_phys.saturating_sub(app),
            mem_total,
            mem_available,
            swap_used: self.sys.used_swap(),
            swap_total: self.sys.total_swap(),
            gpu_pct,
            gpu_power_w: gpu_power,
            gpu_temp_c: gpu_temp,
            gpu_mhz,
            vram_used,
            vram_total,
            gtt_used,
            gtt_total,
            npu_status,
            npu_active_pct,
        };

        let ratio = |a: Option<u64>, b: Option<u64>| a.zip(b).and_then(|(a, b)| (b > 0).then(|| a as f64 / b as f64));
        let point = HostPoint {
            t,
            cpu: now.cpu_pct.map(|v| v / 100.0),
            mem: (mem_total > 0).then(|| used_phys as f64 / mem_total as f64),
            gpu: now.gpu_pct.map(|v| v / 100.0),
            gtt: ratio(gtt_used, gtt_total),
            npu: npu_active_pct,
        };
        if self.series.len() == SERIES_LEN {
            self.series.pop_front();
        }
        self.series.push_back(point);

        Host {
            config: self.config.clone(),
            now,
            series: self.series.iter().cloned().collect(),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::gpu_model_name;

    #[test]
    fn strix_halo_uses_the_revision_to_identify_the_model() {
        for (rev, model) in [
            ("0xc1", "AMD Radeon 8060S"),
            ("D1", "AMD Radeon 8060S"),
            ("0xC2", "AMD Radeon 8050S"),
            ("0Xd4", "AMD Radeon 8050S"),
            ("d5", "AMD Radeon 8040S"),
        ] {
            assert_eq!(gpu_model_name(Some("0x1002"), Some("0x1586"), Some(rev)), model);
        }
    }

    #[test]
    fn missing_or_unknown_pci_identity_does_not_guess_a_model() {
        for rev in [None, Some("ff")] {
            assert_eq!(
                gpu_model_name(Some("1002"), Some("1586"), rev),
                "AMD Radeon · Strix Halo (1002:1586)"
            );
        }
        assert_eq!(gpu_model_name(Some("1002"), Some("164e"), Some("c1")), "AMD Radeon (1002:164e)");
        assert_eq!(gpu_model_name(Some("10de"), Some("1586"), Some("c1")), "PCI GPU (10de:1586)");
        assert!(gpu_model_name(None, None, None).is_empty());
    }
}
