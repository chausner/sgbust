#pragma once

#include <memory>
#include <span>
#include <vector>

namespace sgbust
{
    class BitStreamWriter
    {
        std::vector<unsigned char> buffer;
        unsigned char bitsInLastByte;

    public:
        BitStreamWriter();
        BitStreamWriter(std::span<const unsigned char> data);

        void WriteBits(unsigned int symbol, unsigned int numBits);
        std::tuple<std::unique_ptr<unsigned char[]>, size_t> GetDataAndSize() const;
    };
}