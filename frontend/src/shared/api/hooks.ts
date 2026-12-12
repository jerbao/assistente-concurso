import { useQuery } from '@tanstack/react-query';
import { cabecalhoUsuario, clienteApi, extrairErro } from './cliente';
import type { Edital, ItemMaterial } from './tipos';

export function useHealth() {
  return useQuery<{ status: string; arquitetura: string }, Error>({
    queryKey: ['health'],
    queryFn: async () => {
      const { data, response } = await clienteApi.GET('/health');
      if (!data) throw new Error(extrairErro(undefined, response.status));
      return data;
    },
  });
}

export function useEdital(usuario: string) {
  return useQuery<Edital | null, Error>({
    queryKey: ['edital', usuario],
    queryFn: async () => {
      const { data, error, response } = await clienteApi.GET('/edital', {
        params: { header: cabecalhoUsuario() },
      });
      if (response.status === 404) return null;
      if (error || !data) throw new Error(extrairErro(error, response.status));
      return data;
    },
  });
}

export function useMateriais(usuario: string) {
  return useQuery<ItemMaterial[], Error>({
    queryKey: ['materiais', usuario],
    queryFn: async () => {
      const { data, error, response } = await clienteApi.GET('/material', {
        params: { header: cabecalhoUsuario() },
      });
      if (error || !data) throw new Error(extrairErro(error, response.status));
      return data;
    },
  });
}
