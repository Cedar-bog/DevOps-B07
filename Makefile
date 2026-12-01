CC = gcc
CFLAGS = -O0

.PHONY: clean verify

app: main.o helper.o
	$(CC) $(CFLAGS) -o $@ $^

main.o: main.c shipping.h
	$(CC) $(CFLAGS) -c main.c -o main.o

helper.o: helper.c shipping.h
	$(CC) $(CFLAGS) -c helper.c -o helper.o

clean:
	rm -f app main.o helper.o

verify: app
	test "$$(./app 4)" = "$$(cat expected.txt)"
	test "$$(./app 2)" = "6"
	! ./app 0
