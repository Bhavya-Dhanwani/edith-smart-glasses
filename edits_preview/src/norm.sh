n=$1; a=$2; b=$3
case $n in
 home) c="crop=1920:800:0:8";; element) c="crop=1920:800:0:140";; mark2) c="crop=1920:800:0:140";;
 edith) c="crop=1276:532:2:94,scale=1920:800:flags=lanczos,unsharp=5:5:0.5";;
 vp) c="crop=1920:800:0:140,zscale=t=linear:npl=130,format=gbrpf32le,zscale=p=bt709,tonemap=mobius:param=0.4:desat=0,zscale=t=bt709:m=bt709:r=tv";;
esac
ffmpeg -v error -y -threads 2 -ss $a -to $b -i src/$n.mp4 -an -vf "fps=24000/1001,$c,format=yuv420p" -c:v libx264 -preset ultrafast -crf 16 -g 1 /d/work/clg/edith_tmp/n/${n}_$a.mp4
