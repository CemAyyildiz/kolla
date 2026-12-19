import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ApiError, messageFromBody, request, setUnauthorizedHandler, tokenStore } from "./api";

function mockFetch(status: number, body: unknown, ok = status >= 200 && status < 300) {
  const text = body === undefined ? "" : JSON.stringify(body);
  const res = {
    ok,
    status,
    json: async () => {
      if (!text) throw new Error("no body");
      return JSON.parse(text);
    },
    text: async () => text,
    blob: async () => new Blob([text]),
  };
  const fn = vi.fn(async () => res);
  vi.stubGlobal("fetch", fn);
  return fn;
}

describe("api request", () => {
  beforeEach(() => {
    localStorage.clear();
    setUnauthorizedHandler(null);
  });
  afterEach(() => vi.unstubAllGlobals());

  it("başarılı yanıtı JSON olarak döndürür ve token ekler", async () => {
    tokenStore.set("abc");
    const fetchMock = mockFetch(200, { status: "ok" });
    await expect(request<{ status: string }>("/health")).resolves.toEqual({ status: "ok" });
    const [url, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect(url).toBe("/api/health");
    expect((init.headers as Record<string, string>).Authorization).toBe("Bearer abc");
  });

  it("auth:false iken token göndermez", async () => {
    tokenStore.set("abc");
    const fetchMock = mockFetch(200, []);
    await request("/sim112/packages", { auth: false });
    const [, init] = fetchMock.mock.calls[0] as unknown as [string, RequestInit];
    expect((init.headers as Record<string, string>).Authorization).toBeUndefined();
  });

  it("FastAPI detail metnini hata mesajı yapar", async () => {
    mockFetch(409, { detail: "112 zaten arandı" });
    await expect(request("/incidents/1/call-112", { method: "POST" })).rejects.toMatchObject({
      name: "ApiError",
      status: 409,
      message: "112 zaten arandı",
    });
  });

  it("doğrulama hatası dizisini birleştirir", () => {
    expect(messageFromBody(422, { detail: [{ msg: "alan zorunlu" }, { msg: "çok kısa" }] })).toBe(
      "alan zorunlu; çok kısa",
    );
  });

  it("gövde yoksa durum koduna göre Türkçe mesaj verir", async () => {
    mockFetch(403, undefined);
    await expect(request("/district/report")).rejects.toMatchObject({
      status: 403,
      message: "Bu işlem için yetkiniz yok.",
    });
    expect(messageFromBody(503, null)).toBe("Sunucu hatası. Biraz sonra yeniden deneyin.");
  });

  it("401 yanıtında tokenı siler ve oturum kapatma işleyicisini çağırır", async () => {
    tokenStore.set("expired");
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    mockFetch(401, { detail: "Token süresi doldu" });
    await expect(request("/auth/me")).rejects.toBeInstanceOf(ApiError);
    expect(tokenStore.get()).toBeNull();
    expect(handler).toHaveBeenCalledTimes(1);
  });

  it("hatalı giriş denemesinde (token yokken) oturum kapatma çağrılmaz", async () => {
    const handler = vi.fn();
    setUnauthorizedHandler(handler);
    mockFetch(401, { detail: "Kullanıcı adı veya parola hatalı" });
    await expect(request("/auth/login", { json: {}, auth: false })).rejects.toMatchObject({ status: 401 });
    expect(handler).not.toHaveBeenCalled();
  });

  it("ağ hatasını status 0 olan ApiError'a çevirir", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => {
        throw new TypeError("Failed to fetch");
      }),
    );
    await expect(request("/health")).rejects.toMatchObject({ status: 0 });
  });
});
