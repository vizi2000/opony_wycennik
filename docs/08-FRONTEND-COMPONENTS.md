# 08 - Frontend Components

## Cel
Interfejs użytkownika wycennika opon dostarczony jako projekt React + Vite + TypeScript z TailwindCSS i AG Grid. UI pozwala na przesłanie pliku, obserwowanie statusu przetwarzania oraz przeglądanie wyników z możliwością eksportu.

## Stos technologiczny
- **Vite 5** – bundler i dev server.
- **React 18 + TypeScript** – warstwa komponentów.
- **TailwindCSS 3** – stylowanie.
- **AG Grid 31** – tabela wyników.
- **Headless UI** – modale i dialogi.
- **Axios** – komunikacja z API.

## Struktura katalogu `frontend`
```
frontend/
├── package.json
├── tsconfig.json
├── vite.config.ts
├── tailwind.config.js
├── postcss.config.js
├── index.html
└── src/
    ├── main.tsx
    ├── App.tsx
    ├── index.css
    ├── components/
    │   ├── FileUpload.tsx
    │   ├── ResultsTable.tsx
    │   ├── SimilarMatchesDialog.tsx
    │   └── UploadStatusCard.tsx
    ├── pages/
    │   ├── DashboardPage.tsx
    │   └── UploadHistoryPage.tsx
    ├── services/api.ts
    ├── hooks/
    └── types/pricing.ts
```

## Kluczowe komponenty
- `FileUpload` – obsługa drag & drop (react-dropzone), walidacja formatu, wywołanie `/upload`.
- `UploadStatusCard` – polling statusu z API, pasek postępu, ostrzeżenia/błędy.
- `ResultsTable` – AG Grid z możliwością eksportu plików.
- `SimilarMatchesDialog` – modal z propozycjami podobnych opon.
- `DashboardPage` – główna strona spinająca upload, status i wyniki; zapisuje historię w `localStorage`.
- `UploadHistoryPage` – podgląd zapisanych przesłań (lokalnie w przeglądarce).

## Integracja z API
Plik `src/services/api.ts` zawiera funkcje zgodne z backendowymi endpointami (`/upload`, `/export`, `/competitors/:ean`). Token JWT (jeśli obecny) jest dodawany z `localStorage` do nagłówków.

## Uruchomienie
```
cd frontend
npm install
npm run dev
```
Domyślny adres: `http://localhost:5173`. Backend API wskazujemy zmienną `VITE_API_URL`.

## Następne kroki
1. Podłączyć rzeczywiste endpointy `/pricing/run` i `/competitors/:ean` do backendu.
2. Dodać zarządzanie błędami globalnymi (np. react-query lub redux toolkit query).
3. Przygotować testy komponentów (Vitest/RTL) dla krytycznych widoków.
