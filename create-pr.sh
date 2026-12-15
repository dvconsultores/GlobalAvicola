#!/bin/bash
# create-pr.sh - Automatically create and merge PR using standard merge

# Ensure the GitHub CLI (installed in ~/.local/bin) is found regardless of the terminal's PATH
export PATH="$HOME/.local/bin:$PATH"

set -uo pipefail

BASE_BRANCH="main"
HEAD_BRANCH="develop"
ORG="dvconsultores"

printf '%s\n' "╔════════════════════════════════════════════════════════════╗"
printf '%s\n' "║      AUTO CREATE & MERGE PULL REQUEST                      ║"
printf '%s\n' "╠════════════════════════════════════════════════════════════╣"
printf '%s\n' "║  📌 base:    $BASE_BRANCH                                  ║"
printf '%s\n' "║  📌 compare: $HEAD_BRANCH                                  ║"
printf '%s\n' "║  🔀 merge:   STANDARD (merge commit)                       ║"
printf '%s\n' "║  🏢 Organization: $ORG                                     ║"
printf '%s\n' "╚════════════════════════════════════════════════════════════╝"
echo ""

REPO_NAME="$ORG/GlobalAvicola"

echo ""
echo "📁 Repository: $REPO_NAME"
echo "🔄 Comparing: $HEAD_BRANCH → $BASE_BRANCH"
echo ""

# --- Pre-flight: gh available and authenticated ---
if ! command -v gh >/dev/null 2>&1; then
    echo "❌ gh CLI no encontrado (revisa ~/.local/bin o instala GitHub CLI)"
    exit 1
fi
if ! gh auth status >/dev/null 2>&1; then
    echo "❌ gh no está autenticado. Ejecuta: gh auth login"
    exit 1
fi

# --- Pre-flight: must be something to integrate (GitHub rejects empty PRs) ---
AHEAD_BY=$(gh api "repos/$REPO_NAME/compare/${BASE_BRANCH}...${HEAD_BRANCH}" --jq '.ahead_by' 2>/dev/null)
case "${AHEAD_BY:-}" in
    ''|*[!0-9]*)
        echo "❌ No se pudo comparar $BASE_BRANCH...$HEAD_BRANCH en $REPO_NAME"
        exit 1
        ;;
esac
if [ "$AHEAD_BY" -eq 0 ]; then
    MAIN_SHA=$(gh api "repos/$REPO_NAME/commits/$BASE_BRANCH" --jq '.sha' 2>/dev/null)
    echo "⚪ Nada que integrar: $HEAD_BRANCH no tiene commits sobre $BASE_BRANCH."
    echo "   $BASE_BRANCH y $HEAD_BRANCH apuntan al mismo estado (${MAIN_SHA:0:7})."
    echo "   GitHub no permite un PR vacío; este script no fabrica commits."
    exit 0
fi
echo "📦 Commits a integrar: $AHEAD_BY"
echo ""

# --- Reuse an already open PR instead of failing on create ---
PR_NUMBER=$(gh pr list --repo "$REPO_NAME" --base "$BASE_BRANCH" --head "$HEAD_BRANCH" --state open --json number --jq '.[0].number // empty' 2>/dev/null)

if [ -n "$PR_NUMBER" ]; then
    echo "ℹ️  Ya existe el PR #$PR_NUMBER ($HEAD_BRANCH → $BASE_BRANCH); se reutiliza."
else
    TITLE="${PR_TITLE:-}"
    if [ -z "$TITLE" ]; then
        read -r -p "📝 PR Title: " TITLE || true
    fi
    TITLE=${TITLE:-"Merge develop into main"}

    echo ""
    BODY="${PR_BODY:-}"
    if [ -z "$BODY" ]; then
        read -r -p "📝 PR Description: " BODY || true
    fi
    BODY=${BODY:-"Merging develop into main"}

    # Create the PR
    echo ""
    echo "🚀 Creating pull request..."
    if ! PR_URL=$(gh pr create --repo "$REPO_NAME" --base "$BASE_BRANCH" --head "$HEAD_BRANCH" --title "$TITLE" --body "$BODY"); then
        echo "❌ PR creation failed"
        exit 1
    fi

    # Extract PR number
    PR_NUMBER=$(echo "$PR_URL" | grep -o '[0-9]*$')
    echo "✅ PR #$PR_NUMBER created: $PR_URL"
fi
echo ""

# Automatically merge using standard merge (same as clicking the green button)
echo "🔀 Merging PR #$PR_NUMBER using standard merge..."
gh pr merge "$PR_NUMBER" --repo "$REPO_NAME" --merge
if [ $? -eq 0 ]; then
    echo ""
    echo "✅ PR #$PR_NUMBER merged successfully!"
    echo "📊 Summary:"
    echo "   Base:    $BASE_BRANCH"
    echo "   Compare: $HEAD_BRANCH"
    echo "   Merge:   Standard merge commit ✓"
else
    echo ""
    echo "❌ Merge failed"
    exit 1
fi
