/-
  PANVIEIRA — fatos estruturais do núcleo textual (modelo abstrato).

  Referência: docs/specifications/PANV-CORE-SPEC-v1.0.md, §4.2, §4.3, §5.2.
  Somente a biblioteca padrão do Lean 4 (sem Mathlib). Estas provas tratam de
  um MODELO ABSTRATO (listas e bijeções finitas); a correspondência com a
  implementação Python é descrita em docs/assurance/PANV-CORE-TRACEABILITY-v1.0.md
  e não constitui prova da implementação inteira.
-/

namespace Panvieira

/-! ## SERIALIZE: bijeção reversível (SPEC §4.2, REQ-CORE-013) -/

/-- Bijeção sobre `Fin n`, dada por uma função e sua inversa. -/
structure Bijecao (n : Nat) where
  f : Fin n → Fin n
  g : Fin n → Fin n
  gf : ∀ i, g (f i) = i
  fg : ∀ i, f (g i) = i

/-- `serie k = v (σ.f k)`: corresponde a `Serie.instancias[k] = insts[permutacao[k]]`. -/
def serializar (σ : Bijecao n) (v : Fin n → α) : Fin n → α := fun k => v (σ.f k)

/-- `restaurar i = serie (σ.g i)`: corresponde a `Serie.restaurar()`. -/
def restaurar (σ : Bijecao n) (w : Fin n → α) : Fin n → α := fun i => w (σ.g i)

theorem restaurar_serializar (σ : Bijecao n) (v : Fin n → α) :
    restaurar σ (serializar σ v) = v := by
  funext i
  show v (σ.f (σ.g i)) = v i
  rw [σ.fg]

theorem serializar_restaurar (σ : Bijecao n) (w : Fin n → α) :
    serializar σ (restaurar σ w) = w := by
  funext k
  show w (σ.g (σ.f k)) = w k
  rw [σ.gf]

/-! ## CONTRACT: invariância a permutações (SPEC §4.3, REQ-CORE-004)

  A elegibilidade de um fator é uma propriedade quantificada universalmente
  sobre as instâncias (`∀ i, Q (v i)`); um predicado assim não depende da
  ordem em que as instâncias são apresentadas.
-/

theorem quantificador_invariante (σ : Bijecao n) (Q : α → Prop) (v : Fin n → α) :
    (∀ k, Q (serializar σ v k)) ↔ (∀ i, Q (v i)) := by
  constructor
  · intro h i
    have hk := h (σ.g i)
    unfold serializar at hk
    rw [σ.fg] at hk
    exact hk
  · intro h k
    exact h (σ.f k)

/-! ## Lema 1 (SPEC §5.2, REQ-CORE-016)

  Se Sᵢ = s'ᵢ ++ x com x ≠ [], então x ++ G ocorre em eᵢ = Sᵢ ++ G ++ Cᵢ com
  prefixo s'ᵢ e sufixo Cᵢ, e é estritamente mais longo que G.
-/

theorem lema1_ocorrencia (s' x g c : List α) :
    ∃ p t, p ++ (x ++ g) ++ t = (s' ++ x) ++ g ++ c :=
  ⟨s', c, by simp [List.append_assoc]⟩

theorem lema1_interna (s' x g c : List α) (hs : s' ≠ []) (hc : c ≠ []) :
    ∃ p t, p ≠ [] ∧ t ≠ [] ∧ p ++ (x ++ g) ++ t = (s' ++ x) ++ g ++ c :=
  ⟨s', c, hs, hc, by simp [List.append_assoc]⟩

theorem lema1_mais_longo (x g : List α) (hx : x ≠ []) :
    g.length < (x ++ g).length := by
  cases x with
  | nil => exact absurd rfl hx
  | cons a t => simp only [List.length_append, List.length_cons]; omega

/-! ## Lema 2 (simétrico, prefixo comum de Cᵢ) -/

theorem lema2_ocorrencia (s g y c' : List α) :
    ∃ p t, p ++ (g ++ y) ++ t = s ++ g ++ (y ++ c') :=
  ⟨s, c', by simp [List.append_assoc]⟩

theorem lema2_mais_longo (g y : List α) (hy : y ≠ []) :
    g.length < (g ++ y).length := by
  cases y with
  | nil => exact absurd rfl hy
  | cons a t => simp only [List.length_append, List.length_cons]; omega

/-! ## Contraexemplo de divergência (SPEC §5.4)

  Com S = {a x, c x} e C = {y b, y d}, cada ciclo acrescenta x à esquerda e
  y à direita: Gₖ₊₁ = x ++ Gₖ ++ y. O comprimento cresce 2 por ciclo, logo
  não há ponto fixo.
-/

def passo (x y g : List α) : List α := x ++ g ++ y

theorem divergencia_comprimento (x y g : List α) (hx : x ≠ []) :
    g.length < (passo x y g).length := by
  unfold passo
  cases x with
  | nil => exact absurd rfl hx
  | cons a t => simp only [List.length_append, List.length_cons]; omega

theorem sem_ponto_fixo (x y g : List α) (hx : x ≠ []) : passo x y g ≠ g := by
  intro h
  have := divergencia_comprimento x y g hx
  rw [h] at this
  exact Nat.lt_irrefl _ this

end Panvieira
