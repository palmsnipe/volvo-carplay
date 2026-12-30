# Publishing Northline updates

Follow the [Homebrew repository guide](https://github.com/aaayd/SPAppstore-SampleRepo/blob/main/docs/your-own-repository.md). The catalog lives at the root of `main`. Keep `discoverable` false during vehicle testing. Anyone with the address can still add the repository. Test candidates on a separate branch and add `palmsnipe/volvo-carplay@branch-name` in Homebrew.

1. Keep the application name and package ID stable. For each new binary, increase the numeric `Version` in [app.conf](app.conf), set a new `VersionName` and advance the part revision. Never replace a published ZIP in place. Keep the corresponding source, notices and submodule pin available.
2. Build and run [the app tests](README.md#build-and-test) in a clean checkout. Review the ZIP contents. Use the official [repo-tool.py](https://github.com/aaayd/SPAppstore/blob/337b9fcd93197e13fc7333269defc7ce9ac982e8/tools/repo-tool.py) from a separate checkout of SPAppstore. Use Homebrew 1.7.0 or later to check the app page. Set `STORE` to its absolute path.
3. Run these commands from the Northline checkout for a **new version only**. The tool generates the entry, records size and SHA-256, and keeps at most 12 previous versions. Before running the catalog checks, restore the ZIP that the tool drops from the previous commit and prepend its exact metadata from the previous catalog to `archive.json`. Preserve all earlier entries. Update the version code and part number in the README. Add a heading matching the new version at the top of [the Homebrew changelog](pages/0x000000F2/CHANGELOG.md). Keep the app page and warnings current.

```sh
version=$(awk '$1=="VersionName" {print $3}' app.conf)
zip="build/0x000000F2-$version.zip"
test -f "$zip" && test ! -e "packages/0x000000F2-$version.zip" || exit 1
python "$STORE/tools/repo-tool.py" add . "$zip" --version "$version" \
  --author palmsnipe --icon icon.png --ihu 3.2 \
  --summary "Experimental fullscreen wired CarPlay for Sensus IHU 3.2. Requires factory CarPlay. Optional driver map. Bench testing only. See Park Assist warning."
# Restore the displaced ZIP and update archive.json as described above.
python "$STORE/tools/repo-tool.py" check .
python tests/test_catalog.py -v
```

4. Require all four catalog tests to run. The audio comparison test checks the published 0.4.19 and 0.4.20 ZIPs. The build checks compare the complete payload to the local build, ignoring only the PE link timestamp. Run the [community conflict checker](https://github.com/aaayd/SPAppstore-Repo/blob/main/tools/check-conflicts.py) against both `main` and `beta` of SPAppstore-Repo. With a fetch of both branches in that checkout, set `COMMUNITY` to its absolute path and run the following with Pillow installed.

```sh
GIT_DIR="$COMMUNITY/.git" python "$COMMUNITY/tools/check-conflicts.py" "$PWD" \
  --repo-tool "$STORE/tools/repo-tool.py" --also origin/main --also origin/beta
```

5. Build the desktop service with `python build.py host` inside SPAppstore on Windows. From Northline, run `python "$STORE/tools/repo-tool.py" test .` to exercise installation and removal on temporary storage. Never use vehicle files for this test.
6. Review the staged diff. Publish source, notices, catalog, app page, changelog, icon, archive index and all ZIPs together. Exclude local build directories, vehicle files, logs and USB bundles. After pushing, run `python "$STORE/tools/repo-tool.py" check palmsnipe/volvo-carplay` for main, or append the branch suffix for a candidate. Confirm that the remote version and digest match. A catalog check cannot verify the package ID on a particular car or guarantee recovery.
