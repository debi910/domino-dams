#!/usr/bin/env bash
# Download NHDPlus V2.1 river-network files for the study regions from the EPA public S3 bucket.
# VPU 04 = Great Lakes (Michigan), VPU 03N = South Atlantic North (South Carolina).
set -euo pipefail
OUT=${1:-raw/nhd}; mkdir -p "$OUT"; cd "$OUT"
B=https://dmap-data-commons-ow.s3.amazonaws.com/NHDPlusV21/Data
for f in \
  NHDPlusGL/NHDPlusV21_GL_04_NHDPlusAttributes_14.7z NHDPlusGL/NHDPlusV21_GL_04_NHDSnapshot_08.7z NHDPlusGL/NHDPlusV21_GL_04_EROMExtension_11.7z \
  NHDPlusSA/NHDPlus03N/NHDPlusV21_SA_03N_NHDPlusAttributes_07.7z NHDPlusSA/NHDPlus03N/NHDPlusV21_SA_03N_NHDSnapshot_04.7z NHDPlusSA/NHDPlus03N/NHDPlusV21_SA_03N_EROMExtension_05.7z; do
  curl -sSfO "$B/$f"
done
python -c "import py7zr,glob;[py7zr.SevenZipFile(f).extractall('x') for f in glob.glob('*.7z')]"
