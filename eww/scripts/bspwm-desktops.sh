#!/usr/bin/env bash

current_desktop() {
  bspc query -D -d focused --names
}
current_desktop

bspc subscribe desktop | while read event
do
  current_desktop
done
