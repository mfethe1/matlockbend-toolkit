#!/bin/bash
head -n -14 /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/run_all.sh > temp.sh
cat << 'INNER_EOF' >> temp.sh
echo -e "${GREEN}SUCCESS: $mount is at $usage% capacity.${NC}"
  fi
done

echo -e "\n${YELLOW}[8] Checking Outbound Network Connectivity...${NC}"
if curl -I -s -m 5 https://github.com > /dev/null; then
  echo -e "${GREEN}SUCCESS: Can reach GitHub.${NC}"
else
  echo -e "${RED}FAILED: Cannot reach GitHub.${NC}"
fi

if curl -I -s -m 5 https://api.openai.com > /dev/null; then
  echo -e "${GREEN}SUCCESS: Can reach OpenAI API.${NC}"
else
  echo -e "${RED}FAILED: Cannot reach OpenAI API.${NC}"
fi
INNER_EOF
mv temp.sh /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/run_all.sh
chmod +x /Users/mfethe/openclaw-shared/workspace/agents/macklemore/scripts/run_all.sh
