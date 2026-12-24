#!/bin/bash
# view.sh NN : contact sheet of a lesson
rm -f /tmp/w/figs/pg-*; pdftoppm -r ${2:-75} -png /mnt/project-files/tutorials/lesson-$1-*/lesson-$1-*.pdf /tmp/w/figs/pg; montage /tmp/w/figs/pg-*.png -tile 3x -geometry +4+4 -background '#888' /tmp/w/figs/m.png
