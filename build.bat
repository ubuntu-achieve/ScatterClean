nuitka ^
    --mingw64 ^
    --onefile ^
    --windows-console-mode=disable ^
    --enable-plugin=tk-inter ^
    --include-data-dir=img=img ^
    --windows-icon-from-ico=img/scatter.ico ^
    --lto=yes ^
    --output-dir=build ^
    --remove-output ^
    --jobs=32 ^
    main.py