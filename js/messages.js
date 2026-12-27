// The errors the app can explain: modules throw AppError with a code, and errorText() turns
// the code into a sentence (texts in the 'messages' section).
import { T } from './text.js';

export class AppError extends Error {
  constructor(code, detail = '') {
    super(detail ? `${code}: ${detail}` : code);
    this.name = 'AppError';
    this.code = code;
    this.detail = detail;
  }
}

export const isAppError = (err) => err instanceof AppError || (err && typeof err.code === 'string' && err.name === 'AppError');

const TEXT = {
  'image-type': T('messages.eti_chhobir_phail_noy'),
  'image-big': T('messages.chhobiti_khub_bor_40'),
  'image-decode': T('messages.chhobiti_khola_gel_na'),
  'audio-decode': T('messages.odioti_khola_gel_na'),
  'audio-short': T('messages.rekording_khub_chhot_hoyechhe'),
  'audio-long': T('messages.odioti_khub_lomba_8'),
  'audio-silent': T('messages.kono_aoyaj_paoya_jayoni'),
  'mic-insecure': T('messages.rekord_korote_patati_https'),
  'mic-none': T('messages.ei_dibhaise_maikrophon_paoya'),
  'mic-denied': T('messages.maikrophoner_onumoti_deoya_hoyon'),
  'mic-site': T('messages.ei_oyebosait_nijei_maikrophon'),
  'mic-busy': T('messages.maikrophon_ekhon_ony_kothao'),
  'mic-failed': T('messages.maikrophon_chalu_kora_gel'),
  'record-failed': T('messages.rekording_hoyoni_abar_cheshta'),
  cancelled: T('messages.rekording_batil_hoyechhe'),
  'backup-not-zip': T('messages.eti_thikothak_zip_byakoap'),
  'backup-big': T('messages.byakoap_phailoti_osbabhabik_bor'),
  'backup-no-manifest': T('messages.ei_zip_e_customization'),
  'backup-bad-manifest': T('messages.byakoaper_talikati_pora_gel'),
  'backup-wrong-format': T('messages.eti_amar_bornomalar_byakoap'),
  'backup-newer': T('messages.byakoapoti_oyaper_notun_songskor'),
};

export function errorText(err) {
  if (isAppError(err) && TEXT[err.code]) {
    // a microphone problem also names what the browser said, so it can be looked up
    return err.detail && /^mic-(busy|failed)$/.test(err.code) ? `${TEXT[err.code]} (${err.detail})` : TEXT[err.code];
  }
  console.warn(err);
  return T('messages.kichhu_ekota_thikomoto_hoyoni');
}

/**
 * How to allow the microphone on this device, in a few steps. Pure (the browser's
 * description and touch support are passed in), so every device is unit-tested.
 * An iPad describes itself as a Mac, so a "Mac" with a touchscreen is an iPad.
 */
export function micHelp(ua = globalThis.navigator?.userAgent || '', touchPoints = globalThis.navigator?.maxTouchPoints || 0) {
  const ios = /iPhone|iPad|iPod/.test(ua) || (/Macintosh/.test(ua) && touchPoints > 1);
  if (ios && /CriOS|FxiOS|EdgiOS/.test(ua)) {
    return T('messages.iphone_ipad_e_chrome');
  }
  if (ios) {
    return T('messages.iphone_ipad_e_safari');
  }
  if (/Android/.test(ua)) {
    return T('messages.android_e_chrome_thikanar');
  }
  return T('messages.kompiutare_thikanar_ghorer_bayer');
}
