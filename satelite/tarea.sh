set -e
cd satelite
python serie.py "$CIUDAD"
python cuadros.py "$CIUDAD"
mv salida ../salida; mv compuestos ../compuestos
du -sh ../salida ../compuestos
