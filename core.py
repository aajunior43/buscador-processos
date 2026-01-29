"""
Core functionality for Judicial Process Searcher
Shared module used by both CLI and GUI interfaces
"""

from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import time
import os
from datetime import datetime
import re


def validar_cpf_cnpj(documento):
    """
    Valida se é CPF ou CNPJ válido
    
    Args:
        documento: String com CPF ou CNPJ
        
    Returns:
        tuple: (tipo, documento_formatado, documento_numeros) ou (None, None, None) se inválido
    """
    # Remove caracteres não numéricos
    numeros = re.sub(r'\D', '', documento)
    
    # Verifica se é CPF (11 dígitos)
    if len(numeros) == 11:
        cpf_formatado = f"{numeros[:3]}.{numeros[3:6]}.{numeros[6:9]}-{numeros[9:11]}"
        return ("CPF", cpf_formatado, numeros)
    
    # Verifica se é CNPJ (14 dígitos)
    elif len(numeros) == 14:
        cnpj_formatado = f"{numeros[:2]}.{numeros[2:5]}.{numeros[5:8]}/{numeros[8:12]}-{numeros[12:14]}"
        return ("CNPJ", cnpj_formatado, numeros)
    
    return (None, None, None)


def verificar_e_aguardar_captcha(driver, captcha_callback=None):
    """
    Verifica se há CAPTCHA na página e aguarda resolução manual
    Usa múltiplos métodos de detecção para maior precisão
    
    Args:
        driver: Instância do WebDriver
        captcha_callback: Função opcional para notificar sobre CAPTCHA (para GUI)
                         Deve retornar True quando o usuário resolver o CAPTCHA
    """
    captcha_detectado = False
    
    try:
        # Método 1: Verificar URL
        current_url = driver.current_url
        if "sorry/index" in current_url or "/sorry/" in current_url or "captcha" in current_url.lower():
            captcha_detectado = True
        
        # Método 2: Procurar por texto comum de CAPTCHA
        if not captcha_detectado:
            try:
                page_text = driver.find_element(By.TAG_NAME, "body").text.lower()
                captcha_keywords = [
                    # Inglês
                    "unusual traffic",
                    "captcha",
                    "verify you're not a robot",
                    "verify you are not a robot",
                    "i'm not a robot",
                    "prove you're not a robot",
                    "automated queries",
                    "suspicious activity",
                    # Português BR
                    "tráfego incomum",
                    "tráfego suspeito",
                    "verificar que você não é um robô",
                    "verifique que você não é um robô",
                    "não sou um robô",
                    "prove que você não é um robô",
                    "consultas automatizadas",
                    "atividade suspeita",
                    "confirme que você é humano",
                    "verificação de segurança",
                    "comportamento incomum"
                ]
                
                for keyword in captcha_keywords:
                    if keyword in page_text:
                        captcha_detectado = True
                        break
            except:
                pass
        
        # Método 3: Procurar por elementos visuais de CAPTCHA
        if not captcha_detectado:
            try:
                # Procurar por iframes do reCAPTCHA
                iframes = driver.find_elements(By.TAG_NAME, "iframe")
                for iframe in iframes:
                    src = iframe.get_attribute("src") or ""
                    if "recaptcha" in src.lower() or "captcha" in src.lower():
                        captcha_detectado = True
                        break
            except:
                pass
        
        # Método 4: Procurar por elementos específicos do Google CAPTCHA
        if not captcha_detectado:
            try:
                captcha_selectors = [
                    "div.g-recaptcha",
                    "div#recaptcha",
                    "div[class*='captcha']",
                    "form[action*='captcha']",
                    "div#captcha-form"
                ]
                
                for selector in captcha_selectors:
                    elements = driver.find_elements(By.CSS_SELECTOR, selector)
                    if elements:
                        captcha_detectado = True
                        break
            except:
                pass
        
        # Método 5: Verificar título da página
        if not captcha_detectado:
            try:
                title = driver.title.lower()
                if "captcha" in title or "verify" in title or "unusual traffic" in title:
                    captcha_detectado = True
            except:
                pass
        
    except Exception as e:
        pass
    
    if captcha_detectado:
        if captcha_callback:
            # GUI mode: use callback
            captcha_callback()
        else:
            # CLI mode: console input
            print("\n" + "=" * 80)
            print("⚠️  CAPTCHA DETECTADO!")
            print("=" * 80)
            print("\n🔐 Por favor, resolva o CAPTCHA manualmente no navegador.")
            print("   Após resolver, pressione ENTER aqui para continuar...")
            print()
            input("   Pressione ENTER quando terminar >>> ")
            print("\n✅ Continuando a busca de processos...")
            time.sleep(2)
    
    return captcha_detectado


def buscar_processos_judiciais(documento, pasta_base=None, progress_callback=None, captcha_callback=None):
    """
    Busca processos judiciais relacionados a um CPF/CNPJ
    
    Args:
        documento: CPF ou CNPJ para buscar
        pasta_base: Pasta onde salvar os resultados
        progress_callback: Função para reportar progresso (para GUI)
                          Recebe: (mensagem, porcentagem, tipo)
                          tipo: 'info', 'success', 'warning', 'error'
        captcha_callback: Função para notificar sobre CAPTCHA (para GUI)
    
    Returns:
        dict: Resultados da busca ou None se houver erro
    """
    if pasta_base is None:
        pasta_base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultados")

    def log(mensagem, porcentagem=0, tipo='info'):
        """Helper para logar progresso"""
        if progress_callback:
            progress_callback(mensagem, porcentagem, tipo)
        else:
            print(mensagem)
    
    log("⚖️  Iniciando busca de processos judiciais...", 0, 'info')
    
    # Validar documento
    tipo_doc, doc_formatado, doc_numeros = validar_cpf_cnpj(documento)
    if not tipo_doc:
        log("❌ Documento inválido! Digite um CPF (11 dígitos) ou CNPJ (14 dígitos).", 0, 'error')
        return None
    
    log(f"✅ {tipo_doc} validado: {doc_formatado}", 5, 'success')
    
    driver = None
    
    try:
        # Configurar o ChromeDriver
        log("🚀 Iniciando o navegador Chrome...", 10, 'info')
        service = Service(ChromeDriverManager().install())
        driver = webdriver.Chrome(service=service)
        driver.maximize_window()
        log("✅ Chrome aberto com sucesso!", 15, 'success')
        
        # Lista de buscas a realizar
        buscas = [
            ("Google - Processos Judiciais", 
             f'"{doc_formatado}" OR "{doc_numeros}" ("processo" OR "ação" OR "tribunal") (filetype:pdf OR site:*.jus.br)'),
            
            ("Tribunais de Justiça", 
             f'"{doc_formatado}" OR "{doc_numeros}" site:*.tjsp.jus.br OR site:*.tjrj.jus.br OR site:*.tjmg.jus.br'),
            
            ("Justiça Federal", 
             f'"{doc_formatado}" OR "{doc_numeros}" site:*.jfsp.jus.br OR site:*.jfrj.jus.br OR site:*.trf*.jus.br'),
            
            ("Tribunais Superiores", 
             f'"{doc_formatado}" OR "{doc_numeros}" site:stj.jus.br OR site:stf.jus.br OR site:tst.jus.br'),
            
            ("Jusbrasil", 
             f'"{doc_formatado}" OR "{doc_numeros}" site:jusbrasil.com.br'),
            
            ("Consulta Processual", 
             f'"{doc_formatado}" OR "{doc_numeros}" "consulta processual" OR "número do processo"'),
        ]
        
        # Criar pasta para os resultados
        nome_pasta = f"{tipo_doc}_{doc_numeros}"
        pasta_doc = os.path.join(pasta_base, nome_pasta)
        if not os.path.exists(pasta_doc):
            os.makedirs(pasta_doc)
            log(f"📁 Pasta criada: {pasta_doc}", 20, 'info')
        
        todos_resultados = {}
        total_buscas = len(buscas)
        
        for idx, (tipo_busca, query) in enumerate(buscas):
            porcentagem = 20 + int((idx / total_buscas) * 60)
            log(f"🔍 {tipo_busca}", porcentagem, 'info')
            
            # Acessar o Google
            driver.get("https://www.google.com")
            time.sleep(2)
            
            # Verificar CAPTCHA após acessar o Google
            verificar_e_aguardar_captcha(driver, captcha_callback)
            
            # Encontrar a caixa de pesquisa
            try:
                search_box = WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.NAME, "q"))
                )
                
                # Realizar busca
                search_box.clear()
                search_box.send_keys(query)
                search_box.send_keys(Keys.RETURN)
                time.sleep(3)
                
                # Verificar CAPTCHA após a busca
                verificar_e_aguardar_captcha(driver, captcha_callback)
                
                # Extrair resultados
                resultados = []
                try:
                    # Pegar títulos e links dos resultados
                    search_results = driver.find_elements(By.CSS_SELECTOR, "div.g")
                    
                    for result in search_results[:10]:  # Primeiros 10 resultados
                        try:
                            # Tentar pegar o link
                            link_elem = result.find_element(By.CSS_SELECTOR, "a")
                            link = link_elem.get_attribute("href")
                            
                            # Tentar pegar o título
                            try:
                                title_elem = result.find_element(By.CSS_SELECTOR, "h3")
                                title = title_elem.text
                            except:
                                title = "Sem título"
                            
                            # Tentar pegar a descrição
                            try:
                                desc_elem = result.find_element(By.CSS_SELECTOR, "div.VwiC3b")
                                desc = desc_elem.text
                            except:
                                desc = ""
                            
                            if link and "google.com" not in link:
                                resultados.append({
                                    "titulo": title,
                                    "link": link,
                                    "descricao": desc[:200]  # Limitar descrição
                                })
                        except:
                            continue
                    
                    log(f"✅ {len(resultados)} resultados encontrados", porcentagem + 5, 'success')
                    todos_resultados[tipo_busca] = resultados
                    
                except Exception as e:
                    log(f"⚠️ Erro ao extrair resultados: {str(e)}", porcentagem, 'warning')
                    todos_resultados[tipo_busca] = []
                    
            except Exception as e:
                log(f"⚠️ Erro na busca: {str(e)}", porcentagem, 'warning')
                todos_resultados[tipo_busca] = []
        
        # Salvar resultados
        log("💾 Salvando resultados...", 85, 'info')
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        arquivo_resultado = os.path.join(pasta_doc, f"processos_{timestamp}.txt")
        
        with open(arquivo_resultado, "w", encoding="utf-8") as f:
            f.write(f"# Processos Judiciais - {tipo_doc}: {doc_formatado}\n")
            f.write(f"# Data da busca: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n")
            f.write("="*80 + "\n\n")
            
            total_resultados = 0
            for tipo_busca, resultados in todos_resultados.items():
                f.write(f"\n## {tipo_busca} ({len(resultados)} resultados)\n")
                f.write("-"*80 + "\n\n")
                
                if resultados:
                    for idx, res in enumerate(resultados, 1):
                        f.write(f"{idx}. {res['titulo']}\n")
                        f.write(f"   Link: {res['link']}\n")
                        if res['descricao']:
                            f.write(f"   Descrição: {res['descricao']}\n")
                        f.write("\n")
                    total_resultados += len(resultados)
                else:
                    f.write("Nenhum resultado encontrado.\n\n")
            
            f.write("="*80 + "\n")
            f.write(f"\nTotal: {total_resultados} resultados encontrados\n")
        
        # Salvar também em HTML para melhor visualização
        arquivo_html = os.path.join(pasta_doc, f"processos_{timestamp}.html")
        
        with open(arquivo_html, "w", encoding="utf-8") as f:
            f.write(f"""
<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Processos Judiciais - {doc_formatado}</title>
    <style>
        body {{
            font-family: Arial, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }}
        .header {{
            background-color: #2c3e50;
            color: white;
            padding: 20px;
            border-radius: 5px;
            margin-bottom: 20px;
        }}
        .section {{
            background-color: white;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 5px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .section h2 {{
            color: #2c3e50;
            border-bottom: 2px solid #3498db;
            padding-bottom: 10px;
        }}
        .result {{
            margin-bottom: 20px;
            padding: 15px;
            background-color: #f9f9f9;
            border-left: 4px solid #3498db;
        }}
        .result h3 {{
            margin-top: 0;
            color: #2c3e50;
        }}
        .result a {{
            color: #3498db;
            text-decoration: none;
        }}
        .result a:hover {{
            text-decoration: underline;
        }}
        .description {{
            color: #666;
            margin-top: 10px;
        }}
        .stats {{
            background-color: #ecf0f1;
            padding: 10px;
            border-radius: 5px;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>⚖️ Processos Judiciais</h1>
        <p><strong>{tipo_doc}:</strong> {doc_formatado}</p>
        <p><strong>Data da busca:</strong> {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}</p>
    </div>
""")
            
            total_resultados = 0
            for tipo_busca, resultados in todos_resultados.items():
                f.write(f"""
    <div class="section">
        <h2>{tipo_busca} ({len(resultados)} resultados)</h2>
""")
                
                if resultados:
                    for idx, res in enumerate(resultados, 1):
                        f.write(f"""
        <div class="result">
            <h3>{idx}. {res['titulo']}</h3>
            <p><a href="{res['link']}" target="_blank">{res['link']}</a></p>
            {f'<p class="description">{res["descricao"]}</p>' if res['descricao'] else ''}
        </div>
""")
                    total_resultados += len(resultados)
                else:
                    f.write("<p>Nenhum resultado encontrado.</p>")
                
                f.write("    </div>\n")
            
            f.write(f"""
    <div class="stats">
        <strong>Total de resultados encontrados:</strong> {total_resultados}
    </div>
</body>
</html>
""")
        
        log("✅ Busca concluída com sucesso!", 100, 'success')
        log(f"📄 Arquivo TXT: {arquivo_resultado}", 100, 'info')
        log(f"🌐 Arquivo HTML: {arquivo_html}", 100, 'info')
        log(f"📁 Pasta: {pasta_doc}", 100, 'info')
        
        return {
            'tipo_doc': tipo_doc,
            'doc_formatado': doc_formatado,
            'doc_numeros': doc_numeros,
            'pasta_doc': pasta_doc,
            'arquivo_txt': arquivo_resultado,
            'arquivo_html': arquivo_html,
            'resultados': todos_resultados,
            'total_resultados': sum(len(r) for r in todos_resultados.values())
        }
        
    except Exception as e:
        log(f"❌ Erro ao executar a busca: {str(e)}", 0, 'error')
        return None
    
    finally:
        if driver:
            try:
                driver.quit()
                log("🔒 Navegador fechado.", 100, 'info')
            except:
                pass
