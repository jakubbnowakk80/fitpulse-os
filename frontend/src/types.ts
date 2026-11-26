export interface User {
  id_uzytkownika: number;
  imie: string;
  nazwisko: string;
  email: string;
  rola: "KLIENT" | "TRENER" | "PRACOWNIK" | "ADMIN";
  id_klienta: number | null;
  id_trenera: number | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Plan {
  id_karnetu: number;
  nazwa: string;
  typ_karnetu: "SINGLE_CLUB" | "MULTI_CLUB";
  cena: string;
  waznosc_w_dniach: number;
  aktywny: boolean;
}

export interface ClientMembership {
  id_zakupu: number;
  id_klienta: number;
  id_karnetu: number;
  nazwa_karnetu: string;
  typ_karnetu: string;
  data_zakupu: string;
  data_waznosci: string;
  status: string;
}

export interface Gym {
  id_silowni: number;
  nazwa: string;
  adres: string;
  miasto: string;
}

export interface GroupClass {
  id_zajec: number;
  nazwa: string;
  opis: string | null;
  domyslny_limit_miejsc: number;
}

export interface ScheduleItem {
  id_harmonogramu: number;
  id_zajec: number;
  nazwa_zajec: string;
  opis_zajec: string | null;
  id_silowni: number;
  nazwa_silowni: string;
  miasto: string;
  id_trenera: number;
  data_rozpoczecia: string;
  data_zakonczenia: string;
  limit_miejsc: number;
  zajete_miejsca: number;
  wolne_miejsca: number;
}

export interface Booking {
  id_rezerwacji: number;
  id_harmonogramu: number;
  id_klienta: number;
  nazwa_zajec: string;
  nazwa_silowni: string;
  data_rozpoczecia: string;
  data_rezerwacji: string;
  status: string;
}

export interface NotificationItem {
  id_powiadomienia: number;
  id_uzytkownika: number;
  typ_zdarzenia: string;
  tresc: string;
  status: string;
  data_utworzenia: string;
}

export interface Participant {
  id_rezerwacji: number;
  id_klienta: number;
  status: string;
  data_rezerwacji: string;
}
