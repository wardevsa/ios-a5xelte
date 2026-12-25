# iOS 27.2.1 kernel for the Galaxy S7 (HEROLTE, Exynos 8890)

Built by `.github/workflows/xnu-ios27.yml` from fixed commits. Status: compiles and links, with no instruction newer than ARMv8.0 found in its code. Not run on a phone. Kernels before the S7 had its own boot arguments (`osfmk/arm/herolte_bootargs.h`) cannot run iOS 27: `rootrw=`, `sweetacl=`, the app sandbox and the first clock were the S9's only.

| Layer | Source |
|---|---|
| kernel (xnu-12377 with Darwin 27's calls), build tools, shared drivers | Scion-Project/scion-kernel `7b94c047`, which pins Scion-Project/xnu `2a41aed7` |
| iOS 27.2.1 on ARMv8.0 cores (atomics, FP16, RDM, JIT) | Cypsix/s8plus-ios `ab0f50fe` (`ios27/kernel`) |
| the S7 | `s7-ios27.patch` |

`prep.py` puts the three together. `s7lint.py TREE` looks for calls to code that an S7 build leaves out.

What the S7 patch does: the S8+'s emulation switched on for the S7 (no core here is beyond ARMv8.0 either); the iOS option
sets in `MASTER.arm64.herolte`; this port's own Mali-T880, heat, battery, power-off, drop-zone and routine-island code;
"not here" answers for S9 and S8 hardware, and a refusal to boot with a boot argument that starts one of their drivers.

Not carried over yet: Wi-Fi (`herolte_wifi.c`), Metal. Library injection is `kern.exec_inject` / `sweetinject=`, not `herogl=`.