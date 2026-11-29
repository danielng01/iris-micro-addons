gcc -O3 -s -static iris-micro.c -o iris-micro $(pkg-config --static --libs x11)
