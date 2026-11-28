import { describe, expect, it } from 'vitest';

import type { EspacoDTO, UsuarioDTO } from '@/lib/api';
import { extrairIdDoEspacoNaRota, resolverModoDoShell } from './shell-mode';

const espacoTrabalho: EspacoDTO = {
  id: 'e1',
  nome: 'Neo',
  tipo: 'trabalho',
  criado_em: '2026-11-22T12:00:00Z',
  meta_semanal: 30,
  agentes_sugeridos: false
};

const espacoEstudos: EspacoDTO = {
  id: 'e2',
  nome: 'Faculdade',
  tipo: 'estudos',
  criado_em: '2026-11-22T13:00:00Z',
  meta_semanal: 10,
  agentes_sugeridos: false
};

const usuarioComEspacos: UsuarioDTO = {
  id: 'u1',
  email: 'dev@neo.app',
  nome_exibicao: 'Thalyson',
  primeiro_acesso_concluido: true,
  espacos: [espacoTrabalho, espacoEstudos]
};

describe('0041 shell-mode: extrairIdDoEspacoNaRota', () => {
  it('extrai o ID do Espaço em rotas /dashboard/espacos/<id> e subrotas', () => {
    expect(extrairIdDoEspacoNaRota('/dashboard/espacos/e1')).toBe('e1');
    expect(extrairIdDoEspacoNaRota('/dashboard/espacos/e1/visao')).toBe('e1');
  });

  it('retorna null para rotas globais ou prefixo sem identificador', () => {
    expect(extrairIdDoEspacoNaRota('/dashboard/overview')).toBeNull();
    expect(extrairIdDoEspacoNaRota('/dashboard/profile')).toBeNull();
    expect(extrairIdDoEspacoNaRota('/dashboard/espacos/')).toBeNull();
    expect(extrairIdDoEspacoNaRota('/dashboard/espacos/   ')).toBeNull();
  });
});

describe('0041 matriz de decisão: resolverModoDoShell', () => {
  it('AC-6: mantém sidebar indisponível enquanto a validade/autorização está pendente', () => {
    expect(resolverModoDoShell({ pathname: '/dashboard/overview', usuario: null })).toEqual({
      sidebarDisponivel: false,
      motivo: 'pendente',
      espacoAtivo: null
    });
    expect(resolverModoDoShell({ pathname: '/dashboard/espacos/e1', usuario: undefined })).toEqual({
      sidebarDisponivel: false,
      motivo: 'pendente',
      espacoAtivo: null
    });
  });

  it.each(['/dashboard/overview', '/dashboard', '/dashboard/profile', '/dashboard/profile/security'])(
    'AC-1, AC-2, AC-5: rota global %s mantém sidebar indisponível',
    (pathname) => {
      expect(resolverModoDoShell({ pathname, usuario: usuarioComEspacos })).toEqual({
        sidebarDisponivel: false,
        motivo: 'rota_global',
        espacoAtivo: null
      });
    }
  );

  it('AC-4, AC-6: disponibiliza sidebar com contexto quando o Espaço pertence ao Usuário', () => {
    expect(
      resolverModoDoShell({ pathname: '/dashboard/espacos/e1', usuario: usuarioComEspacos })
    ).toEqual({
      sidebarDisponivel: true,
      motivo: 'espaco_valido',
      espacoAtivo: espacoTrabalho
    });
    expect(
      resolverModoDoShell({ pathname: '/dashboard/espacos/e2/sub', usuario: usuarioComEspacos })
    ).toEqual({
      sidebarDisponivel: true,
      motivo: 'espaco_valido',
      espacoAtivo: espacoEstudos
    });
  });

  it('AC-6: Espaço inexistente ou de terceiro recebem exatamente o mesmo tratamento indisponível', () => {
    const inexistente = resolverModoDoShell({
      pathname: '/dashboard/espacos/nao-existe',
      usuario: usuarioComEspacos
    });
    const deTerceiro = resolverModoDoShell({
      pathname: '/dashboard/espacos/de-outro-usuario',
      usuario: usuarioComEspacos
    });
    const contaSemEspacos = resolverModoDoShell({
      pathname: '/dashboard/espacos/e1',
      usuario: { ...usuarioComEspacos, espacos: [] }
    });
    const semId = resolverModoDoShell({
      pathname: '/dashboard/espacos/',
      usuario: usuarioComEspacos
    });

    expect(inexistente).toEqual({
      sidebarDisponivel: false,
      motivo: 'espaco_indisponivel',
      espacoAtivo: null
    });
    expect(deTerceiro).toEqual(inexistente);
    expect(contaSemEspacos).toEqual(inexistente);
    expect(semId).toEqual({
      sidebarDisponivel: false,
      motivo: 'rota_global',
      espacoAtivo: null
    });
  });
});
