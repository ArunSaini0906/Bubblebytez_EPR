# Bubblebytez Mobile App

Flutter mobile app for Bubblebytez.

## Run

```sh
cd app/mobile-app
flutter pub get
flutter run
```

Use `--dart-define=API_BASE_URL=http://10.0.2.2:8000` for the Android emulator and a device-reachable backend URL for physical APK builds.

## Test From Android Studio

1. Start the backend from the repository root:

```sh
docker compose up backend db-seed
```

2. Confirm the same API used by the web app is running:

```txt
http://localhost:8000/health
```

3. Open `app/mobile-app` in Android Studio.
4. Start an Android emulator.
5. Run the app with the emulator API URL:

```sh
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

For a physical Android phone, use your computer's LAN IP instead of `10.0.2.2`, for example:

```sh
flutter run --dart-define=API_BASE_URL=http://192.168.1.8:8000
```

Make sure the phone and computer are on the same Wi-Fi network and Windows Firewall allows access to port `8000`.

For Android APK:

```sh
cd app/mobile-app
flutter build apk --release --dart-define=API_BASE_URL=https://your-api.example.com
```

For a local Android emulator against the Docker backend and seeded Postgres data:

```sh
cd app/mobile-app
flutter build apk --release --dart-define=API_BASE_URL=http://10.0.2.2:8000
```

For a physical phone, replace `10.0.2.2` with the LAN or production address of the backend, for example `http://192.168.1.8:8000`.

The APK will be created under:

```txt
build/app/outputs/flutter-apk/
```

## Verify

```sh
cd app/mobile-app
dart analyze lib test
flutter test
```

## Demo Login

The seeded demo users use real backend JWT auth.

```txt
Platform super admin: admin@bubblebytez.local / Platform@123
Institute admin: admin1.delhi@bubblebytez.local / Admin@123
Teacher: teacher1.delhi@bubblebytez.local / Teacher@123
Student: student08a01.delhi@bubblebytez.local / Student@123
Parent: parent0001.delhi@bubblebytez.local / Parent@123
```
