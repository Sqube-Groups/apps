# Android downloads

Build and sign locally after the app tests pass. Keep keys off GitHub.
Update the version, increasing version code and SHA-256 in android.json.
Keep the package and certificate unchanged. Update the download row in README.md.
Verify locally with Android SDK build tools 35.0.0 and ANDROID_HOME set.

    python3 release.py reach-alarm /path/to/reach-alarm-1.3.apk

Create a new draft in Sqube-Groups/apps targeting main. Use the slug and
version as the tag, for example reach-alarm-1.3, with a single matching
reach-alarm-1.3.apk attachment. After review and merge, run the workflow
on main with the app slug.

    gh workflow run android.yml --ref main -f app=reach-alarm

Check the published link. This workflow publishes only GitHub downloads.
Play testing requires a separate signed AAB and Google Play review.
