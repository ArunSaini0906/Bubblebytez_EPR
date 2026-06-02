# Bubblebytez Web App

This React UI is served by the Vite project in `app`.

## Run

```sh
cd app
npm install
npm run dev
```

Open `http://localhost:8080`.

The UI expects the backend at `http://localhost:8000` by default. To change it, create `app/.env`:

```txt
VITE_API_URL=http://localhost:8000
```

Demo login:

```txt
admin@bubblebytez.local
Platform@123
```

## APK

```sh
cd app
npm run build
npx cap add android
npx cap sync android
npx cap open android
```

Then build the APK from Android Studio.
