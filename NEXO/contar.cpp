#include "llama.h"
#include <iostream>
#include <string>
int main(int argc,char** argv){
    if(argc!=2) return 1;
    auto p=llama_model_default_params();
    p.vocab_only=true;
    auto m=llama_model_load_from_file(argv[1],p);
    if(!m) return 1;
    std::string line;
    while(std::getline(std::cin,line)){
        auto n=std::stoul(line);
        std::string data(n,' ');
        if(!std::cin.read(data.data(),n)) return 2;
        auto count=-llama_tokenize(llama_model_get_vocab(m),data.data(),n,nullptr,0,false,false);
        if(count<0) return 3;
        std::cout<<count<<'\n';
    }
    llama_model_free(m);
}
