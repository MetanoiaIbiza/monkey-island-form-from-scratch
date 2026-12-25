#!/bin/bash
# The Java part of the app on a simulated Android, several versions one after the other. First: python3 android/build.py
#   android/test/unit.sh                       everything it needs is fetched by Gradle (each version of Android is a file of about 100 MB)
#   android/test/unit.sh -Psdks=24,34          only these versions
#   android/test/unit.sh -Pjars=<folder with android-all-instrumented-*.jar> -Pmonitor=<jar>     without asking for anything else
#   -Praw=1 as well: the folder holds android-all-*.jar, which have not been prepared for this
C=../../out/unit/.gradle; [[ "$*" == *-Praw* ]] && C=$C-raw      # so that both kinds can run at the same time
cd "$(dirname "$0")/unit" && unset JAVA_TOOL_OPTIONS && exec "${GRADLE:-gradle}" --no-daemon --project-cache-dir $C test "$@"
