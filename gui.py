"""
GUI Interface for Judicial Process Searcher
Modern tkinter interface with progress tracking
"""

import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import threading
import os
import webbrowser
from core import validar_cpf_cnpj, buscar_processos_judiciais


class ProcessSearcherGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("⚖️ Buscador de Processos Judiciais")
        self.root.geometry("900x700")
        self.root.minsize(800, 600)
        
        # Cores modernas
        self.colors = {
            'primary': '#2c3e50',
            'secondary': '#3498db',
            'success': '#27ae60',
            'warning': '#f39c12',
            'error': '#e74c3c',
            'bg': '#ecf0f1',
            'white': '#ffffff',
            'text': '#2c3e50',
            'text_light': '#7f8c8d'
        }
        
        self.root.configure(bg=self.colors['bg'])
        
        # Variáveis
        self.searching = False
        self.resultado_info = None
        self.captcha_event = threading.Event()
        
        self.setup_ui()
    
    def setup_ui(self):
        """Configura a interface do usuário"""
        
        # Header
        header_frame = tk.Frame(self.root, bg=self.colors['primary'], pady=20)
        header_frame.pack(fill=tk.X)
        
        title_label = tk.Label(
            header_frame,
            text="⚖️ Buscador de Processos Judiciais",
            font=("Segoe UI", 20, "bold"),
            bg=self.colors['primary'],
            fg=self.colors['white']
        )
        title_label.pack()
        
        subtitle_label = tk.Label(
            header_frame,
            text="Busca processos em tribunais brasileiros por CPF ou CNPJ",
            font=("Segoe UI", 10),
            bg=self.colors['primary'],
            fg=self.colors['white']
        )
        subtitle_label.pack()
        
        # Main container
        main_container = tk.Frame(self.root, bg=self.colors['bg'], padx=20, pady=20)
        main_container.pack(fill=tk.BOTH, expand=True)
        
        # Input Section
        input_frame = tk.LabelFrame(
            main_container,
            text="📋 Dados da Busca",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors['white'],
            fg=self.colors['text'],
            padx=15,
            pady=15
        )
        input_frame.pack(fill=tk.X, pady=(0, 15))
        
        # CPF/CNPJ Label
        doc_label = tk.Label(
            input_frame,
            text="CPF ou CNPJ:",
            font=("Segoe UI", 10),
            bg=self.colors['white'],
            fg=self.colors['text']
        )
        doc_label.grid(row=0, column=0, sticky=tk.W, pady=(0, 5))
        
        # CPF/CNPJ Entry
        self.doc_entry = tk.Entry(
            input_frame,
            font=("Segoe UI", 11),
            width=30
        )
        self.doc_entry.grid(row=1, column=0, sticky=tk.EW, pady=(0, 5))
        self.doc_entry.bind('<KeyRelease>', self.validate_document_realtime)
        
        # Validation label
        self.validation_label = tk.Label(
            input_frame,
            text="Digite 11 dígitos (CPF) ou 14 dígitos (CNPJ)",
            font=("Segoe UI", 9),
            bg=self.colors['white'],
            fg=self.colors['text_light']
        )
        self.validation_label.grid(row=2, column=0, sticky=tk.W, pady=(0, 10))
        
        # Search button
        self.search_button = tk.Button(
            input_frame,
            text="🔍 Buscar Processos",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors['secondary'],
            fg=self.colors['white'],
            activebackground=self.colors['primary'],
            activeforeground=self.colors['white'],
            cursor="hand2",
            padx=20,
            pady=10,
            command=self.start_search
        )
        self.search_button.grid(row=3, column=0, sticky=tk.W)
        
        input_frame.columnconfigure(0, weight=1)
        
        # Progress Section
        progress_frame = tk.LabelFrame(
            main_container,
            text="📊 Progresso",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors['white'],
            fg=self.colors['text'],
            padx=15,
            pady=15
        )
        progress_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Progress bar
        self.progress_bar = ttk.Progressbar(
            progress_frame,
            mode='determinate',
            length=400
        )
        self.progress_bar.pack(fill=tk.X, pady=(0, 10))
        
        # Status label
        self.status_label = tk.Label(
            progress_frame,
            text="Aguardando início da busca...",
            font=("Segoe UI", 10),
            bg=self.colors['white'],
            fg=self.colors['text_light'],
            anchor=tk.W
        )
        self.status_label.pack(fill=tk.X)
        
        # Results Section
        results_frame = tk.LabelFrame(
            main_container,
            text="📄 Resultados",
            font=("Segoe UI", 11, "bold"),
            bg=self.colors['white'],
            fg=self.colors['text'],
            padx=15,
            pady=15
        )
        results_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 15))
        
        # Results text area
        self.results_text = scrolledtext.ScrolledText(
            results_frame,
            font=("Consolas", 9),
            wrap=tk.WORD,
            height=15
        )
        self.results_text.pack(fill=tk.BOTH, expand=True)
        
        # Configure text tags for colors
        self.results_text.tag_config('info', foreground=self.colors['text'])
        self.results_text.tag_config('success', foreground=self.colors['success'], font=("Consolas", 9, "bold"))
        self.results_text.tag_config('warning', foreground=self.colors['warning'])
        self.results_text.tag_config('error', foreground=self.colors['error'], font=("Consolas", 9, "bold"))
        
        # Action buttons
        action_frame = tk.Frame(main_container, bg=self.colors['bg'])
        action_frame.pack(fill=tk.X)
        
        self.open_folder_button = tk.Button(
            action_frame,
            text="📁 Abrir Pasta",
            font=("Segoe UI", 10),
            bg=self.colors['success'],
            fg=self.colors['white'],
            activebackground=self.colors['primary'],
            activeforeground=self.colors['white'],
            cursor="hand2",
            padx=15,
            pady=8,
            command=self.open_results_folder,
            state=tk.DISABLED
        )
        self.open_folder_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.open_html_button = tk.Button(
            action_frame,
            text="🌐 Abrir HTML",
            font=("Segoe UI", 10),
            bg=self.colors['secondary'],
            fg=self.colors['white'],
            activebackground=self.colors['primary'],
            activeforeground=self.colors['white'],
            cursor="hand2",
            padx=15,
            pady=8,
            command=self.open_html_file,
            state=tk.DISABLED
        )
        self.open_html_button.pack(side=tk.LEFT, padx=(0, 10))
        
        self.clear_button = tk.Button(
            action_frame,
            text="🗑️ Limpar",
            font=("Segoe UI", 10),
            bg=self.colors['text_light'],
            fg=self.colors['white'],
            activebackground=self.colors['primary'],
            activeforeground=self.colors['white'],
            cursor="hand2",
            padx=15,
            pady=8,
            command=self.clear_results
        )
        self.clear_button.pack(side=tk.LEFT)
    
    def validate_document_realtime(self, event=None):
        """Valida o documento em tempo real"""
        documento = self.doc_entry.get().strip()
        
        if not documento:
            self.validation_label.config(
                text="Digite 11 dígitos (CPF) ou 14 dígitos (CNPJ)",
                fg=self.colors['text_light']
            )
            return
        
        tipo_doc, doc_formatado, doc_numeros = validar_cpf_cnpj(documento)
        
        if tipo_doc:
            self.validation_label.config(
                text=f"✅ {tipo_doc} válido: {doc_formatado}",
                fg=self.colors['success']
            )
        else:
            self.validation_label.config(
                text="❌ Documento inválido",
                fg=self.colors['error']
            )
    
    def start_search(self):
        """Inicia a busca em uma thread separada"""
        if self.searching:
            messagebox.showwarning("Aviso", "Uma busca já está em andamento!")
            return
        
        documento = self.doc_entry.get().strip()
        
        if not documento:
            messagebox.showerror("Erro", "Por favor, digite um CPF ou CNPJ!")
            return
        
        tipo_doc, doc_formatado, doc_numeros = validar_cpf_cnpj(documento)
        
        if not tipo_doc:
            messagebox.showerror("Erro", "Documento inválido! Digite um CPF (11 dígitos) ou CNPJ (14 dígitos).")
            return
        
        # Limpar resultados anteriores
        self.clear_results()
        
        # Desabilitar botão de busca
        self.search_button.config(state=tk.DISABLED)
        self.searching = True
        
        # Iniciar busca em thread separada
        search_thread = threading.Thread(target=self.perform_search, args=(documento,))
        search_thread.daemon = True
        search_thread.start()
    
    def perform_search(self, documento):
        """Executa a busca de processos"""
        try:
            resultado = buscar_processos_judiciais(
                documento,
                progress_callback=self.update_progress,
                captcha_callback=self.handle_captcha
            )
            
            if resultado:
                self.resultado_info = resultado
                self.root.after(0, self.enable_action_buttons)
        
        except Exception as e:
            self.update_progress(f"❌ Erro: {str(e)}", 0, 'error')
        
        finally:
            self.searching = False
            self.root.after(0, lambda: self.search_button.config(state=tk.NORMAL))
    
    def update_progress(self, mensagem, porcentagem, tipo='info'):
        """Atualiza a barra de progresso e o log"""
        def update():
            # Atualizar barra de progresso
            self.progress_bar['value'] = porcentagem
            
            # Atualizar status
            self.status_label.config(text=mensagem)
            
            # Adicionar ao log
            self.results_text.insert(tk.END, mensagem + "\n", tipo)
            self.results_text.see(tk.END)
        
        self.root.after(0, update)
    
    def handle_captcha(self):
        """Trata detecção de CAPTCHA"""
        self.captcha_event.clear()
        
        def show_captcha_dialog():
            messagebox.showwarning(
                "CAPTCHA Detectado",
                "🔐 CAPTCHA detectado!\n\n"
                "Por favor, resolva o CAPTCHA manualmente no navegador.\n"
                "Clique em OK quando terminar."
            )
            self.captcha_event.set()
        
        self.root.after(0, show_captcha_dialog)
        
        # Aguardar o usuário fechar o diálogo (bloqueia apenas a thread de busca)
        self.captcha_event.wait()
    
    def enable_action_buttons(self):
        """Habilita os botões de ação após busca concluída"""
        self.open_folder_button.config(state=tk.NORMAL)
        self.open_html_button.config(state=tk.NORMAL)
    
    def open_results_folder(self):
        """Abre a pasta de resultados"""
        if self.resultado_info and 'pasta_doc' in self.resultado_info:
            pasta = self.resultado_info['pasta_doc']
            if os.path.exists(pasta):
                os.startfile(pasta)
            else:
                messagebox.showerror("Erro", "Pasta não encontrada!")
    
    def open_html_file(self):
        """Abre o arquivo HTML no navegador"""
        if self.resultado_info and 'arquivo_html' in self.resultado_info:
            arquivo = self.resultado_info['arquivo_html']
            if os.path.exists(arquivo):
                webbrowser.open(f'file://{arquivo}')
            else:
                messagebox.showerror("Erro", "Arquivo HTML não encontrado!")
    
    def clear_results(self):
        """Limpa os resultados"""
        self.results_text.delete(1.0, tk.END)
        self.progress_bar['value'] = 0
        self.status_label.config(text="Aguardando início da busca...")
        self.open_folder_button.config(state=tk.DISABLED)
        self.open_html_button.config(state=tk.DISABLED)
        self.resultado_info = None


def main():
    """Função principal"""
    root = tk.Tk()
    app = ProcessSearcherGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
