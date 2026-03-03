import os
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import urllib3

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

class TestadorProxies:
    def __init__(self):
        self.proxies_validos = []
        self.criterios_selecionados = {}
        self.arquivo_saida = None
    
    def listar_arquivos_txt(self):
        """Lista todos os arquivos .txt da pasta atual"""
        arquivos = [f for f in os.listdir('.') if f.endswith('.txt')]
        
        if not arquivos:
            print("❌ Nenhum arquivo .txt encontrado na pasta!")
            return None
        
        print("\n📁 Arquivos .txt encontrados:\n")
        for i, arquivo in enumerate(arquivos, 1):
            tamanho = os.path.getsize(arquivo)
            print(f"  {i}. {arquivo} ({tamanho} bytes)")
        
        while True:
            try:
                escolha = int(input("\n👉 Selecione o número do arquivo: "))
                if 1 <= escolha <= len(arquivos):
                    return arquivos[escolha - 1]
                else:
                    print("❌ Número inválido!")
            except ValueError:
                print("❌ Digite um número válido!")
    
    def menu_criterios(self):
        """Menu de seleção de critérios de teste"""
        print("\n" + "="*50)
        print("🔍 CRITÉRIOS DE TESTE DISPONÍVEIS")
        print("="*50)
        
        criterios = {
            1: ("Velocidade", {"timeout": 3, "velocidade_minima": True}),
            2: ("Anonimidade", {"anonimidade": True}),
            3: ("Estabilidade", {"multiplos_testes": True}),
            4: ("Completo (Todos)", {"timeout": 3, "velocidade_minima": True, 
                                     "anonimidade": True, "multiplos_testes": True})
        }
        
        for num, (nome, _) in criterios.items():
            print(f"  {num}. {nome}")
        
        while True:
            try:
                escolha = int(input("\n👉 Selecione o critério (1-4): "))
                if escolha in criterios:
                    nome, config = criterios[escolha]
                    self.criterios_selecionados = config
                    print(f"\n✅ Critério selecionado: {nome}")
                    return
                else:
                    print("❌ Número inválido!")
            except ValueError:
                print("❌ Digite um número válido!")
    
    def carregar_proxies(self, arquivo):
        """Carrega proxies do arquivo"""
        try:
            with open(arquivo, 'r') as f:
                proxies = [line.strip() for line in f if line.strip()]
            print(f"\n📥 {len(proxies)} proxies carregadas do arquivo '{arquivo}'")
            return proxies
        except Exception as e:
            print(f"❌ Erro ao carregar arquivo: {e}")
            return []
    
    def criar_arquivo_saida(self):
        """Cria arquivo de saída com timestamp"""
        timestamp = time.strftime("%Y%m%d_%H%M%S")
        self.arquivo_saida = f"proxies_validas_{timestamp}.txt"
        
        with open(self.arquivo_saida, 'w') as f:
            f.write("")
        
        print(f"\n📝 Arquivo de saída criado: {self.arquivo_saida}")
    
    def salvar_proxy_valida(self, proxy):
        """Salva uma proxy válida no arquivo (em tempo real)"""
        try:
            with open(self.arquivo_saida, 'a') as f:
                f.write(f"{proxy}\n")
        except Exception as e:
            print(f"❌ Erro ao salvar proxy: {e}")
    
    def testar_velocidade(self, proxy):
        """Testa velocidade do proxy"""
        try:
            start = time.time()
            response = requests.get(
                'http://httpbin.org/ip',
                proxies={'http': f'http://{proxy}', 'https': f'http://{proxy}'},
                timeout=5,
                verify=False
            )
            elapsed = time.time() - start
            
            if response.status_code != 200:
                return False, "Status inválido"
            
            timeout_limite = self.criterios_selecionados.get("timeout", 5)
            if elapsed > timeout_limite:
                return False, f"Lento ({elapsed:.2f}s)"
            
            return True, f"Rápido ({elapsed:.2f}s)"
        except requests.Timeout:
            return False, "Timeout"
        except Exception as e:
            return False, str(e)
    
    def testar_anonimidade(self, proxy):
        """Testa se o proxy mascara o IP real"""
        try:
            response = requests.get(
                'http://httpbin.org/ip',
                proxies={'http': f'http://{proxy}', 'https': f'http://{proxy}'},
                timeout=5,
                verify=False
            )
            
            if response.status_code == 200:
                data = response.json()
                if 'origin' in data:
                    return True, f"IP: {data['origin']}"
            
            return False, "Não conseguiu obter IP"
        except Exception as e:
            return False, str(e)
    
    def testar_estabilidade(self, proxy):
        """Testa estabilidade com múltiplas requisições"""
        sucessos = 0
        tentativas = 3
        
        for i in range(tentativas):
            try:
                response = requests.get(
                    'http://httpbin.org/ip',
                    proxies={'http': f'http://{proxy}', 'https': f'http://{proxy}'},
                    timeout=5,
                    verify=False
                )
                if response.status_code == 200:
                    sucessos += 1
            except:
                pass
            time.sleep(0.5)
        
        taxa = (sucessos / tentativas) * 100
        if taxa >= 66:
            return True, f"Estável ({taxa:.0f}% sucesso)"
        else:
            return False, f"Instável ({taxa:.0f}% sucesso)"
    
    def testar_proxy(self, proxy):
        """Executa os testes selecionados"""
        resultados = {"proxy": proxy, "valido": True, "detalhes": []}
        
        if self.criterios_selecionados.get("velocidade_minima"):
            valido, msg = self.testar_velocidade(proxy)
            resultados["detalhes"].append(f"Velocidade: {msg}")
            if not valido:
                resultados["valido"] = False
        
        if self.criterios_selecionados.get("anonimidade"):
            valido, msg = self.testar_anonimidade(proxy)
            resultados["detalhes"].append(f"Anonimidade: {msg}")
            if not valido:
                resultados["valido"] = False
        
        if self.criterios_selecionados.get("multiplos_testes"):
            valido, msg = self.testar_estabilidade(proxy)
            resultados["detalhes"].append(f"Estabilidade: {msg}")
            if not valido:
                resultados["valido"] = False
        
        if not self.criterios_selecionados:
            valido, msg = self.testar_velocidade(proxy)
            resultados["detalhes"].append(f"Status: {msg}")
            resultados["valido"] = valido
        
        return resultados
    
    def exibir_resultado(self, resultado):
        """Exibe resultado de forma formatada"""
        status = "✅" if resultado["valido"] else "❌"
        print(f"{status} {resultado['proxy']}")
        for detalhe in resultado["detalhes"]:
            print(f"   └─ {detalhe}")
    
    def testar_proxies(self, proxies):
        """Testa todas as proxies em paralelo"""
        print("\n" + "="*50)
        print("🚀 INICIANDO TESTES")
        print("="*50 + "\n")
        
        with ThreadPoolExecutor(max_workers=10) as executor:
            futures = {executor.submit(self.testar_proxy, proxy): proxy for proxy in proxies}
            
            for future in as_completed(futures):
                resultado = future.result()
                self.exibir_resultado(resultado)
                
                if resultado["valido"]:
                    self.proxies_validos.append(resultado["proxy"])
                    self.salvar_proxy_valida(resultado["proxy"])
    
    def exibir_resumo_final(self):
        """Exibe resumo final dos testes"""
        print("\n" + "="*50)
        print("💾 RESULTADO FINAL")
        print("="*50)
        print(f"✅ {len(self.proxies_validos)} proxies válidas encontradas")
        print(f"📄 Arquivo: {self.arquivo_saida}")
        print("="*50)
    
    def executar(self):
        """Executa o programa completo"""
        print("\n" + "="*50)
        print("🔧 TESTADOR DE PROXIES")
        print("="*50)
        
        arquivo = self.listar_arquivos_txt()
        if not arquivo:
            return

        self.menu_criterios()

        proxies = self.carregar_proxies(arquivo)
        if not proxies:
            return

        self.criar_arquivo_saida()

        self.testar_proxies(proxies)

        self.exibir_resumo_final()

if __name__ == "__main__":
    testador = TestadorProxies()
    testador.executar()
