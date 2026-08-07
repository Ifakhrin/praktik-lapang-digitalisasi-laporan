class ParseWarning:
    ERROR = 'ERROR'
    WARNING = 'WARNING'

    @staticmethod
    def classify_warnings(warnings_list: list[str]) -> tuple[str, list[str]]:
        """
        Mengklasifikasikan daftar string warning ke status akhir:
        - 'BERHASIL' (jika tidak ada warning/error)
        - 'PERLU_KONFIRMASI' (jika ada WARNING)
        - 'GAGAL' (jika ada ERROR)
        """
        if not warnings_list:
            return 'BERHASIL', []

        has_error = any(w.startswith('ERROR') for w in warnings_list)
        has_warning = any(w.startswith('WARNING') for w in warnings_list)

        if has_error:
            status = 'GAGAL'
        elif has_warning:
            status = 'PERLU_KONFIRMASI'
        else:
            status = 'BERHASIL'

        return status, warnings_list
