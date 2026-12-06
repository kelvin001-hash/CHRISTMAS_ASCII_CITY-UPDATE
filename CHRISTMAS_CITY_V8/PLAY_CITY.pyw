# Double-click this file to open the city in its own window (no terminal).
import os, sys
os.chdir(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.getcwd())
import city_v8
city_v8.main()
