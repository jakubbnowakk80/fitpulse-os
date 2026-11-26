import React, { useEffect, useState } from "react";
import { apiFetch } from "./api";
import {
  Booking,
  ClientMembership,
  GroupClass,
  Gym,
  NotificationItem,
  Participant,
  Plan,
  ScheduleItem,
  TokenResponse,
  User,
} from "./types";

type Tab = "schedule" | "plans" | "bookings" | "notifications" | "admin";

function formatDate(iso: string) {
  return new Date(iso).toLocaleString("pl-PL", {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export default function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem("fp_token"));
  const [user, setUser] = useState<User | null>(() => {
    const raw = localStorage.getItem("fp_user");
    return raw ? (JSON.parse(raw) as User) : null;
  });

  // Auth form state
  const [authMode, setAuthMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("klient@fitpulse.pl");
  const [haslo, setHaslo] = useState("klient123");
  const [imie, setImie] = useState("");
  const [nazwisko, setNazwisko] = useState("");

  // App state
  const [tab, setTab] = useState<Tab>("schedule");
  const [message, setMessage] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [loading, setLoading] = useState(false);

  // Domain data
  const [gyms, setGyms] = useState<Gym[]>([]);
  const [classes, setClasses] = useState<GroupClass[]>([]);
  const [schedule, setSchedule] = useState<ScheduleItem[]>([]);
  const [selectedGymId, setSelectedGymId] = useState<string>("");
  const [onlyAvailable, setOnlyAvailable] = useState(false);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [myMemberships, setMyMemberships] = useState<ClientMembership[]>([]);
  const [myBookings, setMyBookings] = useState<Booking[]>([]);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);

  // Staff / Admin state
  const [newPlanName, setNewPlanName] = useState("");
  const [newPlanType, setNewPlanType] = useState<"SINGLE_CLUB" | "MULTI_CLUB">("MULTI_CLUB");
  const [newPlanPrice, setNewPlanPrice] = useState("199.00");
  const [newPlanDays, setNewPlanDays] = useState("30");

  const [newSchedClassId, setNewSchedClassId] = useState("1");
  const [newSchedGymId, setNewSchedGymId] = useState("1");
  const [newSchedStart, setNewSchedStart] = useState(() => {
    const d = new Date(Date.now() + 86400000 * 2);
    d.setMinutes(0, 0, 0);
    return d.toISOString().slice(0, 16);
  });
  const [newSchedLimit, setNewSchedLimit] = useState("12");
  const [participantsModal, setParticipantsModal] = useState<{
    title: string;
    list: Participant[];
  } | null>(null);

  const showNotice = (type: "ok" | "err", text: string) => {
    setMessage({ type, text });
    setTimeout(() => setMessage(null), 5000);
  };

  const logout = () => {
    localStorage.removeItem("fp_token");
    localStorage.removeItem("fp_user");
    setToken(null);
    setUser(null);
    setMyMemberships([]);
    setMyBookings([]);
    setNotifications([]);
  };

  const loadPublicData = async () => {
    try {
      const [g, c, p] = await Promise.all([
        apiFetch<Gym[]>("/api/v1/gyms"),
        apiFetch<GroupClass[]>("/api/v1/classes"),
        apiFetch<Plan[]>("/api/v1/plans"),
      ]);
      setGyms(g);
      setClasses(c);
      setPlans(p);
    } catch (err) {
      showNotice("err", (err as Error).message);
    }
  };

  const loadSchedule = async () => {
    const params = new URLSearchParams();
    if (selectedGymId) params.set("gym_id", selectedGymId);
    if (onlyAvailable) params.set("only_available", "true");
    const qs = params.toString() ? `?${params.toString()}` : "";
    try {
      const data = await apiFetch<ScheduleItem[]>(`/api/v1/schedule${qs}`);
      setSchedule(data);
    } catch (err) {
      showNotice("err", (err as Error).message);
    }
  };

  const loadUserData = async (tok: string, u: User) => {
    try {
      if (u.rola === "KLIENT") {
        const [m, b, n] = await Promise.all([
          apiFetch<ClientMembership[]>("/api/v1/memberships/my", {}, tok),
          apiFetch<Booking[]>("/api/v1/bookings/my", {}, tok),
          apiFetch<NotificationItem[]>("/api/v1/notifications/my", {}, tok),
        ]);
        setMyMemberships(m);
        setMyBookings(b);
        setNotifications(n);
      } else {
        const nPath =
          u.rola === "ADMIN" || u.rola === "PRACOWNIK"
            ? "/api/v1/notifications"
            : "/api/v1/notifications/my";
        const n = await apiFetch<NotificationItem[]>(nPath, {}, tok);
        setNotifications(n);
      }
    } catch (err) {
      if ((err as Error).message.includes("wygasł")) {
        logout();
      }
    }
  };

  useEffect(() => {
    loadPublicData();
  }, []);

  useEffect(() => {
    loadSchedule();
  }, [selectedGymId, onlyAvailable]);

  useEffect(() => {
    if (token && user) {
      loadUserData(token, user);
    }
  }, [token, user]);

  const handleAuthSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      if (authMode === "register") {
        await apiFetch<User>("/api/v1/auth/register", {
          method: "POST",
          body: JSON.stringify({ imie, nazwisko, email, haslo }),
        });
        showNotice("ok", "Konto zostało utworzone. Możesz się teraz zalogować.");
        setAuthMode("login");
      } else {
        const data = await apiFetch<TokenResponse>("/api/v1/auth/login", {
          method: "POST",
          body: JSON.stringify({ email, haslo }),
        });
        localStorage.setItem("fp_token", data.access_token);
        localStorage.setItem("fp_user", JSON.stringify(data.user));
        setToken(data.access_token);
        setUser(data.user);
        setTab(data.user.rola === "KLIENT" ? "schedule" : "admin");
        showNotice("ok", `Zalogowano jako ${data.user.imie} ${data.user.nazwisko} (${data.user.rola}).`);
      }
    } catch (err) {
      showNotice("err", (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handlePurchase = async (planId: number) => {
    if (!token || !user) return;
    setLoading(true);
    try {
      await apiFetch("/api/v1/memberships/purchase", {
        method: "POST",
        body: JSON.stringify({ id_karnetu: planId }),
      }, token);
      showNotice("ok", "Karnet został aktywowany! Powiadomienie zostało wysłane przez RabbitMQ.");
      await loadUserData(token, user);
    } catch (err) {
      showNotice("err", (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleBook = async (scheduleId: number) => {
    if (!token || !user) return;
    setLoading(true);
    try {
      await apiFetch("/api/v1/bookings", {
        method: "POST",
        body: JSON.stringify({ id_harmonogramu: scheduleId }),
      }, token);
      showNotice("ok", "Zarezerwowano miejsce! Sprawdź zakładkę Powiadomienia (EDA).");
      await Promise.all([loadSchedule(), loadUserData(token, user)]);
    } catch (err) {
      showNotice("err", (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleCancelBooking = async (bookingId: number) => {
    if (!token || !user) return;
    setLoading(true);
    try {
      await apiFetch(`/api/v1/bookings/${bookingId}`, { method: "DELETE" }, token);
      showNotice("ok", "Rezerwacja została anulowana, a miejsce wróciło do puli.");
      await Promise.all([loadSchedule(), loadUserData(token, user)]);
    } catch (err) {
      showNotice("err", (err as Error).message);
    } finally {
      setLoading(false);
    }
  };

  const handleCreatePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    try {
      await apiFetch("/api/v1/plans", {
        method: "POST",
        body: JSON.stringify({
          nazwa: newPlanName,
          typ_karnetu: newPlanType,
          cena: parseFloat(newPlanPrice),
          waznosc_w_dniach: parseInt(newPlanDays, 10),
        }),
      }, token);
      setNewPlanName("");
      showNotice("ok", "Dodano nowy plan karnetowy.");
      await loadPublicData();
    } catch (err) {
      showNotice("err", (err as Error).message);
    }
  };

  const handleCreateSchedule = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    const start = new Date(newSchedStart);
    const end = new Date(start.getTime() + 60 * 60 * 1000);
    try {
      await apiFetch("/api/v1/schedule", {
        method: "POST",
        body: JSON.stringify({
          id_zajec: parseInt(newSchedClassId, 10),
          id_silowni: parseInt(newSchedGymId, 10),
          id_trenera: 1,
          data_rozpoczecia: start.toISOString(),
          data_zakonczenia: end.toISOString(),
          limit_miejsc: parseInt(newSchedLimit, 10),
        }),
      }, token);
      showNotice("ok", "Dodano nowe zajęcia do grafiku.");
      await loadSchedule();
    } catch (err) {
      showNotice("err", (err as Error).message);
    }
  };

  const openParticipants = async (item: ScheduleItem) => {
    if (!token) return;
    try {
      const list = await apiFetch<Participant[]>(
        `/api/v1/schedule/${item.id_harmonogramu}/participants`,
        {},
        token
      );
      setParticipantsModal({
        title: `${item.nazwa_zajec} — ${item.nazwa_silowni}`,
        list,
      });
    } catch (err) {
      showNotice("err", (err as Error).message);
    }
  };

  const activeMembership = myMemberships.find((m) => m.status === "AKTYWNY");
  const isStaff = user && ["TRENER", "PRACOWNIK", "ADMIN"].includes(user.rola);

  if (!token || !user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gradient-to-br from-slate-900 via-blue-950 to-slate-900 p-4">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-2xl p-8">
          <div className="text-center mb-6">
            <span className="inline-block px-3 py-1 text-xs font-semibold tracking-wider uppercase rounded-full bg-blue-100 text-blue-800 mb-2">
              FitPulse Polska Sp. z o.o.
            </span>
            <h1 className="text-2xl font-bold text-slate-900">FitPulse OS</h1>
            <p className="text-sm text-slate-500 mt-1">
              Portal Klubowicza i Panel Zarządzania Siecią Siłowni
            </p>
          </div>

          {message && (
            <div
              className={`mb-4 p-3 rounded-lg text-sm ${
                message.type === "ok"
                  ? "bg-emerald-50 text-emerald-800 border border-emerald-200"
                  : "bg-red-50 text-red-800 border border-red-200"
              }`}
            >
              {message.text}
            </div>
          )}

          <div className="flex rounded-lg bg-slate-100 p-1 mb-5">
            <button
              type="button"
              onClick={() => setAuthMode("login")}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition ${
                authMode === "login" ? "bg-white shadow text-blue-900" : "text-slate-600"
              }`}
            >
              Logowanie
            </button>
            <button
              type="button"
              onClick={() => setAuthMode("register")}
              className={`flex-1 py-2 text-sm font-medium rounded-md transition ${
                authMode === "register" ? "bg-white shadow text-blue-900" : "text-slate-600"
              }`}
            >
              Rejestracja
            </button>
          </div>

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            {authMode === "register" && (
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Imię</label>
                  <input
                    required
                    value={imie}
                    onChange={(e) => setImie(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 outline-none"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Nazwisko</label>
                  <input
                    required
                    value={nazwisko}
                    onChange={(e) => setNazwisko(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 outline-none"
                  />
                </div>
              </div>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">E-mail</label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 outline-none"
              />
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Hasło</label>
              <input
                type="password"
                required
                value={haslo}
                onChange={(e) => setHaslo(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-blue-600 outline-none"
              />
            </div>

            <button
              disabled={loading}
              className="w-full py-2.5 bg-blue-900 hover:bg-blue-800 text-white font-semibold rounded-lg text-sm transition disabled:opacity-50"
            >
              {authMode === "login" ? "Zaloguj się" : "Utwórz konto klienta"}
            </button>
          </form>

          <div className="mt-6 pt-4 border-t border-slate-200 text-xs text-slate-500">
            <p className="font-semibold text-slate-700 mb-2">Szybki wybór konta testowego:</p>
            <div className="grid grid-cols-2 gap-2">
              {[
                { label: "Klient", e: "klient@fitpulse.pl", p: "klient123" },
                { label: "Trener", e: "trener@fitpulse.pl", p: "trener123" },
                { label: "Pracownik", e: "pracownik@fitpulse.pl", p: "pracownik123" },
                { label: "Admin", e: "admin@fitpulse.pl", p: "admin123" },
              ].map((acc) => (
                <button
                  key={acc.label}
                  type="button"
                  onClick={() => {
                    setAuthMode("login");
                    setEmail(acc.e);
                    setHaslo(acc.p);
                  }}
                  className="px-2.5 py-1.5 rounded bg-slate-100 hover:bg-blue-50 text-slate-700 hover:text-blue-900 text-left transition"
                >
                  <span className="font-semibold">{acc.label}</span>
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen flex flex-col bg-slate-50">
      {/* Header */}
      <header className="bg-slate-900 text-white shadow">
        <div className="max-w-6xl mx-auto px-4 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-lg bg-blue-600 flex items-center justify-center font-bold text-lg">
              FP
            </div>
            <div>
              <div className="font-bold leading-tight">FitPulse OS</div>
              <div className="text-xs text-slate-400">Mikroserwisy + EDA (MVP)</div>
            </div>
          </div>

          <div className="flex items-center gap-4 text-sm">
            <div className="text-right">
              <div className="font-medium">
                {user.imie} {user.nazwisko}
              </div>
              <div className="text-xs text-blue-300">{user.rola}</div>
            </div>
            <button
              onClick={logout}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs font-medium transition"
            >
              Wyloguj
            </button>
          </div>
        </div>
      </header>

      {/* Navigation */}
      <nav className="bg-white border-b border-slate-200">
        <div className="max-w-6xl mx-auto px-4 flex flex-wrap gap-1">
          {[
            { id: "schedule" as Tab, label: "Grafik zajęć", show: true },
            { id: "plans" as Tab, label: "Karnety", show: true },
            { id: "bookings" as Tab, label: "Moje rezerwacje", show: user.rola === "KLIENT" },
            {
              id: "notifications" as Tab,
              label: `Powiadomienia (${notifications.length})`,
              show: true,
            },
            { id: "admin" as Tab, label: "Panel zarządzania", show: Boolean(isStaff) },
          ]
            .filter((t) => t.show)
            .map((t) => (
              <button
                key={t.id}
                onClick={() => setTab(t.id)}
                className={`px-4 py-3 text-sm font-medium border-b-2 transition ${
                  tab === t.id
                    ? "border-blue-800 text-blue-900"
                    : "border-transparent text-slate-600 hover:text-slate-900"
                }`}
              >
                {t.label}
              </button>
            ))}
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-6xl w-full mx-auto px-4 py-6 flex-1">
        {message && (
          <div
            className={`mb-5 p-3.5 rounded-xl text-sm font-medium ${
              message.type === "ok"
                ? "bg-emerald-50 text-emerald-900 border border-emerald-200"
                : "bg-red-50 text-red-900 border border-red-200"
            }`}
          >
            {message.text}
          </div>
        )}

        {user.rola === "KLIENT" && (
          <div className="mb-6 p-4 rounded-xl bg-white border border-slate-200 flex flex-wrap items-center justify-between gap-3">
            <div>
              <div className="text-xs uppercase tracking-wider text-slate-500 font-semibold">
                Status członkostwa
              </div>
              {activeMembership ? (
                <div className="text-sm font-semibold text-emerald-700 mt-0.5">
                  Aktywny karnet: {activeMembership.nazwa_karnetu} ({activeMembership.typ_karnetu}) — ważny do{" "}
                  {activeMembership.data_waznosci}
                </div>
              ) : (
                <div className="text-sm font-semibold text-amber-700 mt-0.5">
                  Brak aktywnego karnetu — wykup karnet w zakładce „Karnety”, aby rezerwować zajęcia.
                </div>
              )}
            </div>
            {!activeMembership && (
              <button
                onClick={() => setTab("plans")}
                className="px-4 py-2 rounded-lg bg-blue-900 text-white text-xs font-semibold hover:bg-blue-800"
              >
                Wybierz karnet
              </button>
            )}
          </div>
        )}

        {/* TAB 1: SCHEDULE */}
        {tab === "schedule" && (
          <section>
            <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
              <h2 className="text-xl font-bold text-slate-900">Grafik zajęć grupowych</h2>
              <div className="flex flex-wrap items-center gap-3">
                <select
                  value={selectedGymId}
                  onChange={(e) => setSelectedGymId(e.target.value)}
                  className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
                >
                  <option value="">Wszystkie siłownie</option>
                  {gyms.map((g) => (
                    <option key={g.id_silowni} value={g.id_silowni}>
                      {g.nazwa} ({g.miasto})
                    </option>
                  ))}
                </select>
                <label className="flex items-center gap-2 text-sm text-slate-700">
                  <input
                    type="checkbox"
                    checked={onlyAvailable}
                    onChange={(e) => setOnlyAvailable(e.target.checked)}
                    className="rounded"
                  />
                  Tylko wolne miejsca
                </label>
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-4">
              {schedule.map((item) => (
                <div
                  key={item.id_harmonogramu}
                  className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm flex flex-col justify-between"
                >
                  <div>
                    <div className="flex items-start justify-between gap-2">
                      <h3 className="font-bold text-lg text-slate-900">{item.nazwa_zajec}</h3>
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                          item.wolne_miejsca > 0
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-red-100 text-red-800"
                        }`}
                      >
                        Wolne: {item.wolne_miejsca} / {item.limit_miejsc}
                      </span>
                    </div>
                    <p className="text-xs text-slate-500 mt-1">
                      {item.nazwa_silowni} ({item.miasto})
                    </p>
                    {item.opis_zajec && (
                      <p className="text-sm text-slate-600 mt-2">{item.opis_zajec}</p>
                    )}
                    <div className="text-xs font-medium text-blue-900 mt-3">
                      Termin: {formatDate(item.data_rozpoczecia)}
                    </div>
                  </div>

                  <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-end gap-2">
                    {user.rola === "KLIENT" && (
                      <button
                        disabled={loading || item.wolne_miejsca === 0}
                        onClick={() => handleBook(item.id_harmonogramu)}
                        className="px-4 py-2 rounded-lg bg-blue-900 hover:bg-blue-800 text-white text-xs font-semibold disabled:opacity-40 transition"
                      >
                        {item.wolne_miejsca === 0 ? "Brak miejsc" : "Zarezerwuj miejsce"}
                      </button>
                    )}
                    {isStaff && (
                      <button
                        onClick={() => openParticipants(item)}
                        className="px-3 py-2 rounded-lg bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-semibold transition"
                      >
                        Lista uczestników ({item.zajete_miejsca})
                      </button>
                    )}
                  </div>
                </div>
              ))}
            </div>
          </section>
        )}

        {/* TAB 2: PLANS */}
        {tab === "plans" && (
          <section>
            <h2 className="text-xl font-bold text-slate-900 mb-4">Oferta karnetów FitPulse</h2>
            <div className="grid md:grid-cols-3 gap-4">
              {plans.map((p) => (
                <div
                  key={p.id_karnetu}
                  className="bg-white rounded-xl border border-slate-200 p-6 shadow-sm flex flex-col justify-between"
                >
                  <div>
                    <span className="inline-block px-2.5 py-0.5 rounded-full text-xs font-semibold bg-blue-100 text-blue-800">
                      {p.typ_karnetu}
                    </span>
                    <h3 className="font-bold text-lg text-slate-900 mt-2">{p.nazwa}</h3>
                    <div className="text-3xl font-extrabold text-blue-950 mt-3">
                      {p.cena} <span className="text-sm font-medium text-slate-500">PLN</span>
                    </div>
                    <p className="text-xs text-slate-500 mt-1">Ważność: {p.waznosc_w_dniach} dni</p>
                  </div>
                  {user.rola === "KLIENT" && (
                    <button
                      disabled={loading}
                      onClick={() => handlePurchase(p.id_karnetu)}
                      className="mt-5 w-full py-2.5 rounded-lg bg-blue-900 hover:bg-blue-800 text-white text-sm font-semibold disabled:opacity-50 transition"
                    >
                      Kup i aktywuj karnet
                    </button>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* TAB 3: MY BOOKINGS */}
        {tab === "bookings" && (
          <section>
            <h2 className="text-xl font-bold text-slate-900 mb-4">Moje rezerwacje zajęć</h2>
            {myBookings.length === 0 ? (
              <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
                Nie masz jeszcze żadnych rezerwacji.
              </div>
            ) : (
              <div className="space-y-3">
                {myBookings.map((b) => (
                  <div
                    key={b.id_rezerwacji}
                    className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-center justify-between gap-3"
                  >
                    <div>
                      <div className="font-bold text-slate-900">{b.nazwa_zajec}</div>
                      <div className="text-xs text-slate-500">
                        {b.nazwa_silowni} • {formatDate(b.data_rozpoczecia)}
                      </div>
                    </div>
                    <div className="flex items-center gap-3">
                      <span
                        className={`px-2.5 py-1 rounded-full text-xs font-semibold ${
                          b.status === "POTWIERDZONA"
                            ? "bg-emerald-100 text-emerald-800"
                            : "bg-slate-200 text-slate-700"
                        }`}
                      >
                        {b.status}
                      </span>
                      {b.status === "POTWIERDZONA" && (
                        <button
                          disabled={loading}
                          onClick={() => handleCancelBooking(b.id_rezerwacji)}
                          className="px-3 py-1.5 rounded-lg bg-red-50 hover:bg-red-100 text-red-700 text-xs font-semibold transition"
                        >
                          Anuluj
                        </button>
                      )}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* TAB 4: NOTIFICATIONS (EDA) */}
        {tab === "notifications" && (
          <section>
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold text-slate-900">
                Dziennik powiadomień zdarzeniowych (RabbitMQ)
              </h2>
              <button
                onClick={() => loadUserData(token, user)}
                className="px-3 py-1.5 rounded-lg bg-slate-200 hover:bg-slate-300 text-xs font-semibold"
              >
                Odśwież
              </button>
            </div>
            {notifications.length === 0 ? (
              <div className="bg-white rounded-xl border border-slate-200 p-8 text-center text-sm text-slate-500">
                Brak zarejestrowanych powiadomień.
              </div>
            ) : (
              <div className="space-y-3">
                {notifications.map((n) => (
                  <div
                    key={n.id_powiadomienia}
                    className="bg-white rounded-xl border border-slate-200 p-4 flex flex-wrap items-start justify-between gap-2"
                  >
                    <div>
                      <span className="inline-block px-2 py-0.5 rounded bg-blue-100 text-blue-800 text-xs font-mono font-semibold mb-1">
                        {n.typ_zdarzenia}
                      </span>
                      <p className="text-sm text-slate-800">{n.tresc}</p>
                    </div>
                    <div className="text-xs text-slate-400">{formatDate(n.data_utworzenia)}</div>
                  </div>
                ))}
              </div>
            )}
          </section>
        )}

        {/* TAB 5: STAFF / ADMIN PANEL */}
        {tab === "admin" && isStaff && (
          <section className="grid md:grid-cols-2 gap-6">
            {(user.rola === "ADMIN" || user.rola === "PRACOWNIK") && (
              <form
                onSubmit={handleCreatePlan}
                className="bg-white rounded-xl border border-slate-200 p-6 space-y-4"
              >
                <h3 className="font-bold text-lg text-slate-900">Dodaj nowy plan karnetowy</h3>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Nazwa karnetu</label>
                  <input
                    required
                    value={newPlanName}
                    onChange={(e) => setNewPlanName(e.target.value)}
                    placeholder="np. Student Off-Peak"
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
                <div className="grid grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Typ</label>
                    <select
                      value={newPlanType}
                      onChange={(e) => setNewPlanType(e.target.value as "SINGLE_CLUB" | "MULTI_CLUB")}
                      className="w-full px-2 py-2 border border-slate-300 rounded-lg text-sm"
                    >
                      <option value="SINGLE_CLUB">SINGLE_CLUB</option>
                      <option value="MULTI_CLUB">MULTI_CLUB</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Cena (PLN)</label>
                    <input
                      type="number"
                      step="0.01"
                      required
                      value={newPlanPrice}
                      onChange={(e) => setNewPlanPrice(e.target.value)}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-600 mb-1">Dni</label>
                    <input
                      type="number"
                      required
                      value={newPlanDays}
                      onChange={(e) => setNewPlanDays(e.target.value)}
                      className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                    />
                  </div>
                </div>
                <button className="px-4 py-2 rounded-lg bg-blue-900 text-white text-sm font-semibold hover:bg-blue-800">
                  Utwórz karnet
                </button>
              </form>
            )}

            <form
              onSubmit={handleCreateSchedule}
              className="bg-white rounded-xl border border-slate-200 p-6 space-y-4"
            >
              <h3 className="font-bold text-lg text-slate-900">Dodaj termin do grafiku</h3>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Zajęcia</label>
                  <select
                    value={newSchedClassId}
                    onChange={(e) => setNewSchedClassId(e.target.value)}
                    className="w-full px-2 py-2 border border-slate-300 rounded-lg text-sm"
                  >
                    {classes.map((c) => (
                      <option key={c.id_zajec} value={c.id_zajec}>
                        {c.nazwa}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">Siłownia</label>
                  <select
                    value={newSchedGymId}
                    onChange={(e) => setNewSchedGymId(e.target.value)}
                    className="w-full px-2 py-2 border border-slate-300 rounded-lg text-sm"
                  >
                    {gyms.map((g) => (
                      <option key={g.id_silowni} value={g.id_silowni}>
                        {g.nazwa}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">
                    Data rozpoczęcia
                  </label>
                  <input
                    type="datetime-local"
                    required
                    value={newSchedStart}
                    onChange={(e) => setNewSchedStart(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">
                    Limit miejsc
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={100}
                    required
                    value={newSchedLimit}
                    onChange={(e) => setNewSchedLimit(e.target.value)}
                    className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
                  />
                </div>
              </div>
              <button className="px-4 py-2 rounded-lg bg-blue-900 text-white text-sm font-semibold hover:bg-blue-800">
                Dodaj do grafiku
              </button>
            </form>
          </section>
        )}
      </main>

      {/* Participants Modal */}
      {participantsModal && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center p-4 z-50">
          <div className="bg-white rounded-xl max-w-md w-full p-6 shadow-xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="font-bold text-slate-900">{participantsModal.title}</h3>
              <button
                onClick={() => setParticipantsModal(null)}
                className="text-slate-500 hover:text-slate-800 text-sm font-bold"
              >
                ✕
              </button>
            </div>
            {participantsModal.list.length === 0 ? (
              <p className="text-sm text-slate-500">Brak zapisanych uczestników.</p>
            ) : (
              <ul className="space-y-2 text-sm">
                {participantsModal.list.map((p) => (
                  <li
                    key={p.id_rezerwacji}
                    className="p-2.5 rounded-lg bg-slate-50 border border-slate-200 flex justify-between"
                  >
                    <span>Klient #{p.id_klienta}</span>
                    <span className="text-xs text-emerald-700 font-semibold">{p.status}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
