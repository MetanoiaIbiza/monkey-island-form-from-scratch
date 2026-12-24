#!/bin/bash
# makes the data of the pair that is not in the repository out of what is there (data/base.npz, shirt_sim.npz, trousers_a.npz, clothes/): the film version of the dog, fur, folds, trouser textures.  parts/pair/make.sh   (half a minute)
set -e; cd /tmp/vedra/film/parts/pair; P="/tmp/vedra/fit/venv/bin/python -I"
$P dev/mkdog.py; mv data/dog.npz dev/_dog0.npz      # the dog as modelled
$P dev/mkfur.py; $P dev/fixsit.py                   # his fur; then the shape is corrected for sitting -> data/dog.npz
$P dev/folds_shirt.py; $P dev/folds_tr.py; $P dev/mktex_tr.py
