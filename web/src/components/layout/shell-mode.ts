import type { EspacoDTO, UsuarioDTO } from '@/lib/api';

const PREFIXO_ESPACO = '/dashboard/espacos/';

export type ModoDoShell =
  | {
      sidebarDisponivel: false;
      motivo: 'pendente' | 'rota_global' | 'espaco_indisponivel';
      espacoAtivo: null;
    }
  | {
      sidebarDisponivel: true;
      motivo: 'espaco_valido';
      espacoAtivo: EspacoDTO;
    };

/** Extrai o identificador do Espaço da rota `/dashboard/espacos/<id>`, se presente. */
export function extrairIdDoEspacoNaRota(pathname: string): string | null {
  if (!pathname.startsWith(PREFIXO_ESPACO)) return null;
  const segmento = pathname.slice(PREFIXO_ESPACO.length).split('/')[0]?.trim() ?? '';
  return segmento.length > 0 ? segmento : null;
}

/**
 * Resolve a disponibilidade estrutural da sidebar a partir da rota atual e do Usuário autenticado
 * (spec 0041, AC-1, AC-2, AC-4, AC-5, AC-6).
 */
export function resolverModoDoShell(params: {
  pathname: string;
  usuario: UsuarioDTO | null | undefined;
}): ModoDoShell {
  const { pathname, usuario } = params;

  if (!usuario) {
    return { sidebarDisponivel: false, motivo: 'pendente', espacoAtivo: null };
  }

  const espacoId = extrairIdDoEspacoNaRota(pathname);
  if (!espacoId) {
    return { sidebarDisponivel: false, motivo: 'rota_global', espacoAtivo: null };
  }

  const espacoAtivo = usuario.espacos.find((e) => e.id === espacoId) ?? null;
  if (!espacoAtivo) {
    return { sidebarDisponivel: false, motivo: 'espaco_indisponivel', espacoAtivo: null };
  }

  return { sidebarDisponivel: true, motivo: 'espaco_valido', espacoAtivo };
}
